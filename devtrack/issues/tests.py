import json
import tempfile
from pathlib import Path
from django.test import Client, TestCase, override_settings

from issues.models import BaseEntity, CriticalIssue, Issue, LowPriorityIssue, Reporter


class OOPModelTests(TestCase):
    def test_base_entity_is_abstract(self):
        with self.assertRaises(TypeError):
            BaseEntity()

    def test_reporter_validation_and_to_dict(self):
        reporter = Reporter(1, 'Ada Lovelace', 'ada@example.com', 'backend')
        reporter.validate()
        self.assertEqual(
            reporter.to_dict(),
            {
                'id': 1,
                'name': 'Ada Lovelace',
                'email': 'ada@example.com',
                'team': 'backend',
            },
        )

        with self.assertRaisesRegex(ValueError, 'Name cannot be empty'):
            Reporter(2, '', 'ada@example.com', 'backend').validate()

        with self.assertRaisesRegex(ValueError, 'Invalid email'):
            Reporter(2, 'Ada', 'invalid-email', 'backend').validate()

    def test_issue_validation_and_describe_polymorphism(self):
        critical = CriticalIssue(1, 'Auth crash', 'Details', 'open', 'critical', 1)
        critical.validate()
        self.assertEqual(
            critical.describe(),
            '[URGENT] Auth crash — needs immediate attention',
        )

        low = LowPriorityIssue(2, 'Minor typo', 'Details', 'open', 'low', 1)
        low.validate()
        self.assertEqual(
            low.describe(),
            'Minor typo — low priority, handle when free',
        )

        medium = Issue(3, 'Slow query', 'Details', 'in_progress', 'medium', 1)
        medium.validate()
        self.assertEqual(medium.describe(), 'Slow query [medium]')

        with self.assertRaisesRegex(ValueError, 'Title cannot be empty'):
            Issue(4, '', 'Details', 'open', 'high', 1).validate()

        with self.assertRaisesRegex(ValueError, 'Invalid status'):
            Issue(4, 'Valid title', 'Details', 'unknown', 'high', 1).validate()

        with self.assertRaisesRegex(ValueError, 'Invalid priority'):
            Issue(4, 'Valid title', 'Details', 'open', 'urgent', 1).validate()


class APIEndpointTests(TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_dir = Path(self.temp_dir.name)
        (self.base_dir / 'reporters.json').write_text('[]', encoding='utf-8')
        (self.base_dir / 'issues.json').write_text('[]', encoding='utf-8')
        self.override = override_settings(BASE_DIR=self.base_dir)
        self.override.enable()
        self.client = Client()

    def tearDown(self):
        self.override.disable()
        self.temp_dir.cleanup()

    def test_reporter_endpoints(self):
        # Create reporter
        resp = self.client.post(
            '/api/reporters/',
            data=json.dumps({
                'id': 1,
                'name': 'Grace Hopper',
                'email': 'grace@example.com',
                'team': 'backend',
            }),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.json()['name'], 'Grace Hopper')

        # Duplicate ID fails with 400
        dup_resp = self.client.post(
            '/api/reporters/',
            data=json.dumps({
                'id': 1,
                'name': 'Someone Else',
                'email': 'other@example.com',
                'team': 'devops',
            }),
            content_type='application/json',
        )
        self.assertEqual(dup_resp.status_code, 400)

        # Invalid email fails with 400
        bad_resp = self.client.post(
            '/api/reporters/',
            data=json.dumps({
                'id': 2,
                'name': 'Alan',
                'email': 'not-an-email',
                'team': 'frontend',
            }),
            content_type='application/json',
        )
        self.assertEqual(bad_resp.status_code, 400)
        self.assertEqual(bad_resp.json(), {'error': 'Invalid email'})

        # List all reporters
        list_resp = self.client.get('/api/reporters/')
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(len(list_resp.json()), 1)

        # Get reporter by id
        get_resp = self.client.get('/api/reporters/?id=1')
        self.assertEqual(get_resp.status_code, 200)
        self.assertEqual(get_resp.json()['email'], 'grace@example.com')

        # Missing reporter -> 404
        not_found = self.client.get('/api/reporters/?id=99')
        self.assertEqual(not_found.status_code, 404)
        self.assertEqual(not_found.json(), {'error': 'Reporter not found'})

    def test_issue_endpoints(self):
        # Critical issue matches sample request/response
        resp_critical = self.client.post(
            '/api/issues/',
            data=json.dumps({
                'id': 1,
                'title': 'Login button not working on mobile',
                'description': 'Users on iOS 17 cannot tap the login button',
                'status': 'open',
                'priority': 'critical',
                'reporter_id': 1,
            }),
            content_type='application/json',
        )
        self.assertEqual(resp_critical.status_code, 201)
        body = resp_critical.json()
        self.assertEqual(
            body['message'],
            '[URGENT] Login button not working on mobile — needs immediate attention',
        )
        self.assertIn('created_at', body)

        # Low priority issue
        resp_low = self.client.post(
            '/api/issues/',
            data=json.dumps({
                'id': 2,
                'title': 'Align footer spacing',
                'description': '2px off on tablet',
                'status': 'resolved',
                'priority': 'low',
                'reporter_id': 1,
            }),
            content_type='application/json',
        )
        self.assertEqual(resp_low.status_code, 201)
        self.assertEqual(
            resp_low.json()['message'],
            'Align footer spacing — low priority, handle when free',
        )

        # Medium priority issue uses base Issue.describe()
        resp_med = self.client.post(
            '/api/issues/',
            data=json.dumps({
                'id': 3,
                'title': 'Cache miss spike',
                'description': 'Redis hit rate dropped',
                'status': 'open',
                'priority': 'medium',
                'reporter_id': 1,
            }),
            content_type='application/json',
        )
        self.assertEqual(resp_med.status_code, 201)
        self.assertEqual(resp_med.json()['message'], 'Cache miss spike [medium]')

        # Validation failure -> 400
        resp_bad = self.client.post(
            '/api/issues/',
            data=json.dumps({
                'id': 4,
                'title': '',
                'description': 'Missing title',
                'status': 'open',
                'priority': 'high',
                'reporter_id': 1,
            }),
            content_type='application/json',
        )
        self.assertEqual(resp_bad.status_code, 400)
        self.assertEqual(resp_bad.json(), {'error': 'Title cannot be empty'})

        # Get all issues
        all_resp = self.client.get('/api/issues/')
        self.assertEqual(all_resp.status_code, 200)
        self.assertEqual(len(all_resp.json()), 3)

        # Get single issue by id
        single_resp = self.client.get('/api/issues/?id=1')
        self.assertEqual(single_resp.status_code, 200)
        self.assertEqual(single_resp.json()['title'], 'Login button not working on mobile')

        # Not found -> 404
        missing_resp = self.client.get('/api/issues/?id=999')
        self.assertEqual(missing_resp.status_code, 404)
        self.assertEqual(missing_resp.json(), {'error': 'Issue not found'})

        # Filter by status
        open_resp = self.client.get('/api/issues/?status=open')
        self.assertEqual(open_resp.status_code, 200)
        self.assertEqual(len(open_resp.json()), 2)

        resolved_resp = self.client.get('/api/issues/?status=resolved')
        self.assertEqual(resolved_resp.status_code, 200)
        self.assertEqual(len(resolved_resp.json()), 1)

        # Invalid status filter -> 400
        bad_filter = self.client.get('/api/issues/?status=invalid')
        self.assertEqual(bad_filter.status_code, 400)
