import pytest

from app.models.course import Course
from app.models.enrollment import Enrollment
from app.extensions import db


def auth(token):
    return {'Authorization': f'Bearer {token}'}


@pytest.mark.enrollments
class TestEnrollmentCreation:
    """Test self-enrollment and manager bulk enrollment."""

    def test_employee_can_enroll_in_published_course(
        self, client, employee_token, employee_user, published_course
    ):
        response = client.post(
            '/api/enrollments',
            headers=auth(employee_token),
            json={'course_id': published_course.id},
        )

        assert response.status_code == 201
        assert response.json['enrolled'] == [
            {'user_id': employee_user.id, 'email': employee_user.email}
        ]
        assert Enrollment.query.filter_by(
            user_id=employee_user.id, course_id=published_course.id
        ).first() is not None

    def test_duplicate_enrollment_is_reported(
        self, client, employee_token, published_course
    ):
        payload = {'course_id': published_course.id}
        first = client.post('/api/enrollments', headers=auth(employee_token), json=payload)
        second = client.post('/api/enrollments', headers=auth(employee_token), json=payload)

        assert first.status_code == 201
        assert second.status_code == 201
        assert second.json['enrolled'] == []
        assert len(second.json['already_enrolled']) == 1

    def test_cannot_enroll_in_unpublished_course(
        self, client, employee_token, draft_course
    ):
        response = client.post(
            '/api/enrollments',
            headers=auth(employee_token),
            json={'course_id': draft_course.id},
        )

        assert response.status_code == 400
        assert 'unpublished' in response.json['error'].lower()

    def test_employee_cannot_bulk_enroll(
        self, client, employee_token, employee_user, published_course
    ):
        response = client.post(
            '/api/enrollments',
            headers=auth(employee_token),
            json={
                'course_id': published_course.id,
                'user_ids': [employee_user.id],
            },
        )

        assert response.status_code == 403

    def test_manager_can_bulk_enroll_company_users(
        self, client, manager_token, manager_user, employee_user, published_course
    ):
        response = client.post(
            '/api/enrollments',
            headers=auth(manager_token),
            json={
                'course_id': published_course.id,
                'user_ids': [manager_user.id, employee_user.id],
            },
        )

        assert response.status_code == 201
        assert {item['user_id'] for item in response.json['enrolled']} == {
            manager_user.id,
            employee_user.id,
        }

    def test_manager_cannot_enroll_user_from_another_company(
        self, client, manager_token, employee_user, other_company_user, published_course
    ):
        response = client.post(
            '/api/enrollments',
            headers=auth(manager_token),
            json={
                'course_id': published_course.id,
                'user_ids': [employee_user.id, other_company_user.id],
            },
        )

        assert response.status_code == 400
        assert 'invalid' in response.json['error'].lower()

    def test_other_company_course_cannot_be_enrolled(
        self, client, company, another_company, admin_user, other_company_token
    ):
        foreign_course = Course(
            company_id=another_company.id,
            instructor_id=admin_user.id,
            title='Foreign Published Course',
            is_published=True,
        )
        db.session.add(foreign_course)
        db.session.commit()

        response = client.post(
            '/api/enrollments',
            headers=auth(other_company_token),
            json={'course_id': foreign_course.id},
        )

        assert response.status_code == 201

        main_company_course = Course(
            company_id=company.id,
            instructor_id=admin_user.id,
            title='Main Company Course',
            is_published=True,
        )
        db.session.add(main_company_course)
        db.session.commit()

        response = client.post(
            '/api/enrollments',
            headers=auth(other_company_token),
            json={'course_id': main_company_course.id},
        )
        assert response.status_code == 404


@pytest.mark.enrollments
class TestEnrollmentManagement:
    """Test listing, unenrolling and student rosters."""

    def test_my_courses_includes_progress(
        self, client, employee_token, published_course
    ):
        client.post(
            '/api/enrollments',
            headers=auth(employee_token),
            json={'course_id': published_course.id},
        )

        response = client.get('/api/enrollments/my-courses', headers=auth(employee_token))

        assert response.status_code == 200
        assert response.json['total_enrolments'] == 1
        item = response.json['enrollments'][0]
        assert item['course']['id'] == published_course.id
        assert item['progress_percentage'] == 0
        assert item['total_lessons'] == 2

    def test_employee_can_unenroll_self(
        self, client, employee_token, employee_user, published_course
    ):
        client.post(
            '/api/enrollments',
            headers=auth(employee_token),
            json={'course_id': published_course.id},
        )
        enrollment = Enrollment.query.filter_by(user_id=employee_user.id).first()

        response = client.delete(
            f'/api/enrollments/{enrollment.id}', headers=auth(employee_token)
        )

        assert response.status_code == 200
        assert Enrollment.query.get(enrollment.id) is None

    def test_employee_cannot_unenroll_another_user(
        self, client, manager_token, employee_token, manager_user, published_course
    ):
        client.post(
            '/api/enrollments',
            headers=auth(manager_token),
            json={
                'course_id': published_course.id,
                'user_ids': [manager_user.id],
            },
        )
        enrollment = Enrollment.query.filter_by(user_id=manager_user.id).first()

        response = client.delete(
            f'/api/enrollments/{enrollment.id}', headers=auth(employee_token)
        )

        assert response.status_code == 403

    def test_manager_can_view_course_students(
        self, client, manager_token, employee_user, published_course
    ):
        client.post(
            '/api/enrollments',
            headers=auth(manager_token),
            json={
                'course_id': published_course.id,
                'user_ids': [employee_user.id],
            },
        )

        response = client.get(
            f'/api/enrollments/courses/{published_course.id}/students',
            headers=auth(manager_token),
        )

        assert response.status_code == 200
        assert response.json['total'] == 1
        student = response.json['students'][0]
        assert student['user']['id'] == employee_user.id
        assert student['progress']['total_lessons'] == 2
