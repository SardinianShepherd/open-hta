"""Map the G-BA's documented judgement to a display tag. Never use trial statistics."""


def finding_tag(finding):
    status = finding['status']
    direction = finding['agency_direction']
    impact = finding['rating_impact']
    neutral = impact in ('no_impact', 'not_stated')
    if status in ('unusable', 'rejected', 'unavailable', 'not_reported', 'no_data'):
        if direction == 'not_stated' and (neutral or impact == 'limits_certainty'):
            return 'Not usable'
    elif status == 'supplementary' and direction == 'not_stated' and neutral:
        return 'No rating impact'
    elif status == 'assessed':
        if direction == 'no_difference' and neutral:
            return 'No difference'
        if direction == 'favourable' and impact == 'supports':
            return 'Favourable'
        if direction == 'unfavourable' and impact in ('detracts', 'not_stated'):
            return 'Negative'
        if impact == 'no_impact' and direction in ('favourable', 'unfavourable', 'not_stated'):
            return 'No rating impact'
    raise ValueError(f"Check the G-BA judgement for {finding['endpoint_code']} "
                     f"({status}, {direction}, {impact}) against the written reasons")
