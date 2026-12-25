"""Map G-BA judgements to display tags and check the underlying evidence links."""


def finding_tag(finding):
    status = finding['status']
    direction = finding['agency_direction']
    impact = finding['rating_impact']
    neutral = impact in ('no_impact', 'not_stated')
    # Some reports retain a measured direction even for excluded or
    # supplementary results. Only accept documented combinations.
    if status in ('unusable', 'rejected', 'unavailable', 'not_reported', 'no_data'):
        if direction == 'not_stated' and (neutral or impact == 'limits_certainty'):
            return 'Not usable'
        if status in ('unusable', 'unavailable') and (direction, impact) == ('not_stated', 'reduces'):
            return 'Not usable'
        if status == 'unusable' and neutral and direction in ('no_difference', 'unfavourable'):
            return 'Not usable'
        if status == 'unusable' and (direction, impact) == ('favourable', 'no_impact'):
            return 'Not usable'
    elif status == 'supplementary' and neutral:
        if direction in ('not_stated', 'no_difference', 'favourable'):
            return 'No rating impact'
        if direction == 'unfavourable' and impact == 'no_impact':
            return 'No rating impact'
    elif status == 'assessed':
        # A neutral finding can limit the extent or support non-inferiority.
        if direction == 'no_difference' and (neutral or impact in ('reduces', 'supports')):
            return 'No difference'
        if direction == 'favourable' and impact == 'supports':
            return 'Favourable'
        if direction == 'unfavourable' and impact in ('detracts', 'reduces', 'not_stated'):
            return 'Negative'
        if impact == 'no_impact' and direction in ('favourable', 'unfavourable', 'not_stated'):
            return 'No rating impact'
    raise ValueError(f"Check the G-BA judgement for {finding['endpoint_code']} "
                     f"({status}, {direction}, {impact}) against the written reasons")


def analysis_index(doc, check):
    """Index actual owners and locations independently of the links in findings."""
    result = {}
    for section, id_field in [('pivotal_trials', 'trial_id'), ('additional_evidence', 'evidence_id')]:
        for i, study in enumerate(doc[section]):
            for j, endpoint in enumerate(study['endpoints']):
                for k, analysis in enumerate(endpoint['analyses']):
                    aid = analysis['id']
                    check(aid not in result, 'duplicate analysis ' + aid)
                    path = f'/{section}/{i}/endpoints/{j}/analyses/{k}'
                    result[aid] = (study[id_field], endpoint['code'], analysis, path)
    return result


def check_finding_links(doc, group, finding, analyses, check):
    """Check agency analyses and separate contextual trial-paper links."""
    primary = finding['evidence_id']
    code = finding['endpoint_code']
    allowed = set(group['pivotal_trial_ids'] + group['additional_evidence_ids'])
    check(primary in allowed, 'unlinked evidence ' + primary)
    additional = next((e for e in doc['additional_evidence'] if e['evidence_id'] == primary), {})
    ids = finding['analysis_ids']
    links = finding.get('analysis_links')
    check(ids and len(ids) == len(set(ids)), 'missing or duplicate finding links ' + code)
    if links is not None:
        check([link['analysis_id'] for link in links] == ids, 'finding links order ' + code)
    owners = set()
    agency = []
    for i, aid in enumerate(ids):
        check(aid in analyses, 'finding links ' + aid)
        if aid not in analyses:
            continue
        owner, endpoint, analysis, path = analyses[aid]
        owners.add(owner)
        agency.append(analysis)
        check(owner in allowed and endpoint == code and group['group_id'] in analysis.get('group_ids', [])
              and not analysis['source'].startswith('publication'), 'finding links ' + aid)
        if links is None:
            check(owner == primary, 'finding links ' + aid)
        elif i < len(links):
            link = links[i]
            check(link['evidence_id'] == owner and link['analysis_path'] == path and
                  link.get('source', analysis['source']) == analysis['source'], 'finding links ' + aid)
    # Pooled results sometimes have only the contributing trials' estimates.
    if additional.get('type') in ('meta_analysis', 'indirect_comparison', 'pooled_analysis'):
        contributors = {s if isinstance(s, str) else s.get('trial_id')
                        for s in additional.get('contributing_studies', [])}
        linked_trials = owners.intersection(group['pivotal_trial_ids'])
        check(linked_trials <= contributors and (primary in owners or owners <= contributors),
              'finding contributors ' + primary)
    else:
        check(primary in owners, 'finding links ' + primary)
    for link in finding.get('publication_links', []):
        aid = link['analysis_id']
        check(aid in analyses, 'publication link ' + aid)
        if aid not in analyses:
            continue
        owner, endpoint, analysis, path = analyses[aid]
        source = analysis['source']
        check(owner in owners and owner == link['evidence_id'] and endpoint == code and
              path == link['analysis_path'] and source.startswith('publication') and
              link.get('source') == source and not analysis.get('group_ids') and
              doc['sources'][source]['url'] == analysis['source_url'].split('#')[0],
              'publication link ' + aid)
    check_finding_sources(doc, finding, additional, agency, check)


def check_finding_sources(doc, finding, additional, agency, check):
    refs = finding['references']
    error = 'finding sources ' + finding['endpoint_code']
    for ref in refs:
        last = doc['sources'].get(ref['source'], {}).get('pages', 0)
        check(ref.get('pdf_pages') and all(1 <= p <= last for p in ref['pdf_pages']), error)
    sources = {r['source'] for r in refs}
    check(any(r['source'] in ('decision', 'reasons') and r.get('role') != 'context_only'
              for r in refs), error)
    coverage = finding.get('source_coverage')
    if coverage is None:
        check({'decision', 'reasons'} <= sources, error)
        return
    # A transfer from another population may appear only in the reasons.
    # A decision can explicitly report absent data without further discussion.
    if coverage == 'transfer_in_reasons_only':
        source = 'reasons'
        check(additional.get('type') == 'evidence_transfer', error)
    elif coverage == 'no_data_in_decision_only':
        source = 'decision'
        check(finding['status'] == 'unavailable' and all(
            a['status'] == 'unavailable' and a['data'] is None and a.get('gap_reason')
            for a in agency), error)
    else:
        check(False, error)
        return
    pages = {p for r in refs if r.get('role') != 'context_only' for p in r.get('pdf_pages', [])}
    check(sources == {source} and agency and bool(pages), error)
    for a in agency:
        cited = {p for r in a['references'] if r['source'] == source for p in r.get('pdf_pages', [])}
        check(a['source'] == source and cited and cited <= pages, error)
