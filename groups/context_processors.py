def sidebar(request):
    """Daten für die Seitenleiste: eigene Gruppen und welcher Bereich gerade offen ist."""
    if not request.user.is_authenticated:
        return {}
    match = request.resolver_match
    return {
        'sidebar_groups': request.user.lunch_groups.all(),
        'current_group_id': match.kwargs.get('group_id') if match else None,
        'current_section': match.namespace if match else '',
    }