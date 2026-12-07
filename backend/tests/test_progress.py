import pytest

from app.models.lesson import Lesson


def auth(token):
    return {'Authorization': f'Bearer {token}'}


def enroll(client, token, course_id):
    return client.post(
        '/api/enrollments',
        headers=auth(token),
        json={'course_id': course_id},
    )


def ordered_lessons(course):
    return course.lessons.order_by(Lesson.order_index).all()


@pytest.mark.progress
class TestLessonProgress:
    """Test completion transitions and enrollment status updates."""

    def test_must_be_enrolled_before_completing_lesson(
        self, client, employee_token, published_course
    ):
        lesson = ordered_lessons(published_course)[0]

        response = client.post(
            f'/api/progress/lessons/{lesson.id}/complete', headers=auth(employee_token)
        )

        assert response.status_code == 403
        assert 'enrolled' in response.json['error'].lower()

    def test_completing_first_lesson_marks_enrollment_in_progress(
        self, client, employee_token, published_course
    ):
        enroll(client, employee_token, published_course.id)
        first_lesson = ordered_lessons(published_course)[0]

        response = client.post(
            f'/api/progress/lessons/{first_lesson.id}/complete',
            headers=auth(employee_token),
        )

        assert response.status_code == 200
        assert response.json['course_progress'] == {
            'completed_lessons': 1,
            'total_lessons': 2,
            'progress_percentage': 50.0,
            'course_status': 'in_progress',
        }

    def test_completing_all_lessons_completes_course(
        self, client, employee_token, published_course
    ):
        enroll(client, employee_token, published_course.id)
        lessons = ordered_lessons(published_course)

        for lesson in lessons:
            response = client.post(
                f'/api/progress/lessons/{lesson.id}/complete',
                headers=auth(employee_token),
            )

        assert response.status_code == 200
        assert response.json['course_progress']['course_status'] == 'completed'
        assert response.json['course_progress']['progress_percentage'] == 100.0

        summary = client.get('/api/progress/my-progress', headers=auth(employee_token))
        assert summary.status_code == 200
        assert summary.json['summary']['completed_courses'] == 1
        assert summary.json['courses'][0]['status'] == 'completed'

    def test_completing_same_lesson_twice_is_idempotent(
        self, client, employee_token, published_course
    ):
        enroll(client, employee_token, published_course.id)
        lesson = ordered_lessons(published_course)[0]
        url = f'/api/progress/lessons/{lesson.id}/complete'

        first = client.post(url, headers=auth(employee_token))
        second = client.post(url, headers=auth(employee_token))

        assert first.status_code == 200
        assert second.status_code == 200
        assert 'already' in second.json['message'].lower()

    def test_marking_lesson_incomplete_reopens_course(
        self, client, employee_token, published_course
    ):
        enroll(client, employee_token, published_course.id)
        for lesson in ordered_lessons(published_course):
            client.post(
                f'/api/progress/lessons/{lesson.id}/complete',
                headers=auth(employee_token),
            )
        lesson = ordered_lessons(published_course)[1]

        response = client.post(
            f'/api/progress/lessons/{lesson.id}/incomplete',
            headers=auth(employee_token),
        )
        assert response.status_code == 200
        assert response.json['progress']['completed'] is False

        course_progress = client.get(
            f'/api/progress/courses/{published_course.id}', headers=auth(employee_token)
        )
        assert course_progress.json['enrollment']['status'] == 'in_progress'
        assert course_progress.json['progress']['progress_percentage'] == 50.0

    def test_course_progress_includes_per_lesson_flags(
        self, client, employee_token, published_course
    ):
        enroll(client, employee_token, published_course.id)
        first_lesson = ordered_lessons(published_course)[0]
        client.post(
            f'/api/progress/lessons/{first_lesson.id}/complete',
            headers=auth(employee_token),
        )

        response = client.get(
            f'/api/progress/courses/{published_course.id}', headers=auth(employee_token)
        )

        assert response.status_code == 200
        assert [item['completed'] for item in response.json['lessons']] == [True, False]
        assert response.json['progress']['completed_lessons'] == 1

    def test_lesson_from_another_company_is_hidden(
        self, client, other_company_token, published_course
    ):
        lesson = ordered_lessons(published_course)[0]

        response = client.post(
            f'/api/progress/lessons/{lesson.id}/complete',
            headers=auth(other_company_token),
        )

        assert response.status_code == 404
