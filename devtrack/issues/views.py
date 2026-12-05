import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from issues.models import CriticalIssue, Issue, LowPriorityIssue, Reporter
from issues.storage import load_records, save_records

REPORTERS_FILE = 'reporters.json'
ISSUES_FILE = 'issues.json'


def _parse_json_body(request):
    """Parse a JSON object from the request body."""
    try:
        data = json.loads(request.body.decode('utf-8') or '{}')
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, JsonResponse({'error': 'Invalid JSON payload'}, status=400)
    if not isinstance(data, dict):
        return None, JsonResponse({'error': 'JSON body must be an object'}, status=400)
    return data, None


def _resolve_id(data, existing_records):
    """Return explicit id from payload, or auto-assign the next sequential integer id."""
    if 'id' in data and data['id'] is not None:
        return data['id']
    return max((record['id'] for record in existing_records), default=0) + 1


def _find_by_id(records, raw_id, entity_name):
    """Look up a single record by integer id, returning (JsonResponse)."""
    try:
        target_id = int(raw_id)
    except (TypeError, ValueError):
        return JsonResponse({'error': 'Invalid id parameter'}, status=400)

    for record in records:
        if record['id'] == target_id:
            return JsonResponse(record, status=200)
    return JsonResponse({'error': f'{entity_name} not found'}, status=404)


def _create_issue_instance(data, issue_id):
    """Instantiate Issue or a priority-specific subclass from request payload."""
    priority = data.get('priority')
    args = (
        issue_id,
        data.get('title', ''),
        data.get('description', ''),
        data.get('status', ''),
        priority,
        data.get('reporter_id'),
    )
    if priority == 'critical':
        return CriticalIssue(*args)
    if priority == 'low':
        return LowPriorityIssue(*args)
    return Issue(*args)


@csrf_exempt
def reporters_view(request):
    """Handle POST /api/reporters/ and GET /api/reporters/ endpoints."""
    if request.method == 'POST':
        data, error_response = _parse_json_body(request)
        if error_response:
            return error_response

        reporters = load_records(REPORTERS_FILE)
        reporter_id = _resolve_id(data, reporters)
        reporter = Reporter(
            id=reporter_id,
            name=data.get('name', ''),
            email=data.get('email', ''),
            team=data.get('team', ''),
        )
        try:
            reporter.validate()
        except ValueError as exc:
            return JsonResponse({'error': str(exc)}, status=400)

        if any(existing['id'] == reporter.id for existing in reporters):
            return JsonResponse({'error': f'Reporter with id {reporter.id} already exists'}, status=400)

        record = reporter.to_dict()
        reporters.append(record)
        save_records(REPORTERS_FILE, reporters)
        return JsonResponse(record, status=201)

    if request.method == 'GET':
        reporters = load_records(REPORTERS_FILE)
        reporter_id = request.GET.get('id')
        if reporter_id is not None:
            return _find_by_id(reporters, reporter_id, 'Reporter')
        return JsonResponse(reporters, safe=False, status=200)

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@csrf_exempt
def issues_view(request):
    """Handle POST /api/issues/ and GET /api/issues/ endpoints."""
    if request.method == 'POST':
        data, error_response = _parse_json_body(request)
        if error_response:
            return error_response

        issues = load_records(ISSUES_FILE)
        issue_id = _resolve_id(data, issues)
        issue = _create_issue_instance(data, issue_id)
        try:
            issue.validate()
        except ValueError as exc:
            return JsonResponse({'error': str(exc)}, status=400)

        if any(existing['id'] == issue.id for existing in issues):
            return JsonResponse({'error': f'Issue with id {issue.id} already exists'}, status=400)

        record = issue.to_dict()
        issues.append(record)
        save_records(ISSUES_FILE, issues)

        response_data = dict(record)
        response_data['message'] = issue.describe()
        return JsonResponse(response_data, status=201)

    if request.method == 'GET':
        issues = load_records(ISSUES_FILE)
        issue_id = request.GET.get('id')
        if issue_id is not None:
            return _find_by_id(issues, issue_id, 'Issue')

        status_filter = request.GET.get('status')
        if status_filter is not None:
            if status_filter not in Issue.ALLOWED_STATUSES:
                return JsonResponse(
                    {
                        'error': (
                            f"Invalid status '{status_filter}'. "
                            f"Must be one of: {', '.join(Issue.ALLOWED_STATUSES)}"
                        )
                    },
                    status=400,
                )
            filtered = [issue for issue in issues if issue.get('status') == status_filter]
            return JsonResponse(filtered, safe=False, status=200)

        return JsonResponse(issues, safe=False, status=200)

    return JsonResponse({'error': 'Method not allowed'}, status=405)
