import pytest

from app.extensions import db
from app.models.course import Course
from app.models.lesson import Lesson
from app.models.user import User


def auth(token):
    return {'Authorization': f'Bearer {token}'}


@pytest.mark.courses
class TestCourseVisibility:
    """Test tenant scoping and publication filtering."""

    def test_employee_sees_only_published_courses(
        self, client, employee_token, published_course, draft_course
    ):
        response = client.get('/api/courses', headers=auth(employee_token))

        assert response.status_code == 200
        assert response.json['total'] == 1
        assert [item['id'] for item in response.json['courses']] == [published_course.id]

    def test_manager_can_filter_by_published_status(
        self, client, manager_token, published_course, draft_course
    ):
        response = client.get(
            '/api/courses?is_published=false', headers=auth(manager_token)
        )

        assert response.status_code == 200
        assert [item['id'] for item in response.json['courses']] == [draft_course.id]

    def test_course_from_another_company_is_hidden(
        self,
        client,
        another_company,
        admin_user,
        manager_token,
        employee_token,
        other_company_token,
        published_course,
    ):
        foreign_course = Course(
            company_id=another_company.id,
            instructor_id=admin_user.id,
            title='Foreign Course',
            is_published=True,
        )
        db.session.add(foreign_course)
        db.session.commit()

        # Users from the first company cannot see the second company's course.
        for token in (manager_token, employee_token):
            response = client.get(
                f'/api/courses/{foreign_course.id}', headers=auth(token)
            )
            assert response.status_code == 404
            assert 'course' in response.json['error'].lower()

        # The second-company user can see their own course...
        response = client.get(
            f'/api/courses/{foreign_course.id}', headers=auth(other_company_token)
        )
        assert response.status_code == 200

        # ...but cannot see the first company's course.
        response = client.get(
            f'/api/courses/{published_course.id}', headers=auth(other_company_token)
        )
        assert response.status_code == 404


@pytest.mark.courses
class TestCourseManagement:
    """Test create/update/publish/delete rules."""

    def test_manager_can_create_course(self, client, manager_token, company, manager_user):
        response = client.post('/api/courses', headers=auth(manager_token), json={
            'title': 'New Course',
            'description': 'A reusable test course',
            'is_published': False,
        })

        assert response.status_code == 201
        assert response.json['course']['title'] == 'New Course'
        course = Course.query.get(response.json['course']['id'])
        assert course.company_id == company.id
        assert course.instructor_id == manager_user.id

    def test_employee_cannot_create_course(self, client, employee_token):
        response = client.post('/api/courses', headers=auth(employee_token), json={
            'title': 'Forbidden Course',
        })

        assert response.status_code == 403

    def test_other_manager_cannot_update_course(
        self, client, company, draft_course
    ):
        other_manager = User(
            company_id=company.id,
            email='second-manager@testco.com',
            first_name='Second',
            last_name='Manager',
            role='manager',
            is_active=True,
        )
        other_manager.set_password('manager456')
        db.session.add(other_manager)
        db.session.commit()
        login = client.post('/api/auth/login', json={
            'email': other_manager.email,
            'password': 'manager456',
        })
        token = login.json['access_token']

        response = client.put(
            f'/api/courses/{draft_course.id}',
            headers=auth(token),
            json={'title': 'Not Allowed'},
        )

        assert response.status_code == 403
        assert 'permission' in response.json['error'].lower()

    def test_admin_can_update_any_course_in_company(
        self, client, admin_token, draft_course
    ):
        response = client.put(
            f'/api/courses/{draft_course.id}',
            headers=auth(admin_token),
            json={'title': 'Admin Updated'},
        )

        assert response.status_code == 200
        assert response.json['course']['title'] == 'Admin Updated'

    def test_publish_requires_at_least_one_lesson(
        self, client, manager_token, draft_course
    ):
        response = client.post(
            f'/api/courses/{draft_course.id}/publish', headers=auth(manager_token)
        )

        assert response.status_code == 400
        assert 'lessons' in response.json['error'].lower()

        lesson = Lesson(
            course_id=draft_course.id,
            title='First Lesson',
            content_type='text',
            order_index=1,
        )
        db.session.add(lesson)
        db.session.commit()

        response = client.post(
            f'/api/courses/{draft_course.id}/publish', headers=auth(manager_token)
        )
        assert response.status_code == 200
        assert response.json['course']['is_published'] is True

    def test_cannot_delete_course_with_enrollments(
        self, client, manager_token, employee_token, published_course
    ):
        enroll = client.post(
            '/api/enrollments',
            headers=auth(employee_token),
            json={'course_id': published_course.id},
        )
        assert enroll.status_code == 201

        response = client.delete(
            f'/api/courses/{published_course.id}', headers=auth(manager_token)
        )

        assert response.status_code == 400
        assert 'enrollments' in response.json['error'].lower()

    def test_manager_can_delete_empty_course(
        self, client, manager_token, draft_course
    ):
        response = client.delete(
            f'/api/courses/{draft_course.id}', headers=auth(manager_token)
        )

        assert response.status_code == 200
        assert Course.query.get(draft_course.id) is None
