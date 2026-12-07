import io

import pytest

from app.extensions import db
from app.models.lesson import Lesson


def auth(token):
    return {'Authorization': f'Bearer {token}'}


@pytest.mark.lessons
class TestLessonVisibility:
    """Test lesson scoping and ordering."""

    def test_employee_sees_published_course_lessons(
        self, client, employee_token, published_course
    ):
        response = client.get(
            f'/api/courses/{published_course.id}/lessons',
            headers=auth(employee_token),
        )

        assert response.status_code == 200
        assert response.json['total'] == 2
        assert [item['order_index'] for item in response.json['lessons']] == [1, 2]

    def test_employee_cannot_see_draft_course_lessons(
        self, client, employee_token, manager_token, draft_course
    ):
        lesson = Lesson(
            course_id=draft_course.id,
            title='Hidden Lesson',
            content_type='text',
            order_index=1,
        )
        db.session.add(lesson)
        db.session.commit()

        denied = client.get(
            f'/api/courses/{draft_course.id}/lessons', headers=auth(employee_token)
        )
        assert denied.status_code == 404

        allowed = client.get(
            f'/api/courses/{draft_course.id}/lessons', headers=auth(manager_token)
        )
        assert allowed.status_code == 200

    def test_lesson_from_another_company_is_hidden(
        self, client, other_company_token, published_course
    ):
        lesson = published_course.lessons.order_by(Lesson.order_index).first()

        response = client.get(
            f'/api/lessons/{lesson.id}', headers=auth(other_company_token)
        )

        assert response.status_code == 404


@pytest.mark.lessons
class TestLessonManagement:
    """Test create, update, reorder and delete rules."""

    def test_manager_can_create_lesson(self, client, manager_token, published_course):
        response = client.post(
            f'/api/courses/{published_course.id}/lessons',
            headers=auth(manager_token),
            json={
                'title': 'Third Lesson',
                'description': '  Trimmed description  ',
                'content_type': 'text',
                'duration_minutes': 10,
            },
        )

        assert response.status_code == 201
        assert response.json['lesson']['order_index'] == 3
        assert response.json['lesson']['description'] == 'Trimmed description'

    def test_invalid_content_type_is_rejected(
        self, client, manager_token, published_course
    ):
        response = client.post(
            f'/api/courses/{published_course.id}/lessons',
            headers=auth(manager_token),
            json={'title': 'Bad Lesson', 'content_type': 'game'},
        )

        assert response.status_code == 400
        assert 'content_type' in response.json['error'].lower()

    def test_negative_duration_is_rejected(
        self, client, manager_token, published_course
    ):
        response = client.post(
            f'/api/courses/{published_course.id}/lessons',
            headers=auth(manager_token),
            json={'title': 'Bad Lesson', 'duration_minutes': -5},
        )

        assert response.status_code == 400
        assert 'duration_minutes' in response.json['error'].lower()

    def test_employee_cannot_create_lesson(self, client, employee_token, published_course):
        response = client.post(
            f'/api/courses/{published_course.id}/lessons',
            headers=auth(employee_token),
            json={'title': 'Forbidden'},
        )

        assert response.status_code == 403

    def test_reorder_shifts_other_lessons(
        self, client, manager_token, published_course
    ):
        lessons = published_course.lessons.order_by(Lesson.order_index).all()
        first, second = lessons

        response = client.put(
            f'/api/lessons/{second.id}/reorder',
            headers=auth(manager_token),
            json={'new_order': 1},
        )

        assert response.status_code == 200
        assert response.json['shifted_count'] == 1
        updated = published_course.lessons.order_by(Lesson.order_index).all()
        assert [lesson.id for lesson in updated] == [second.id, first.id]
        assert [lesson.order_index for lesson in updated] == [1, 2]

    def test_delete_closes_ordering_gap(self, client, manager_token, published_course):
        lessons = published_course.lessons.order_by(Lesson.order_index).all()
        first, second = lessons

        response = client.delete(
            f'/api/lessons/{first.id}', headers=auth(manager_token)
        )

        assert response.status_code == 200
        assert response.json['reordered_count'] == 1
        db.session.refresh(second)
        assert second.order_index == 1


@pytest.mark.lessons
class TestLessonContent:
    """Test upload and authenticated content delivery."""

    def test_manager_can_upload_and_read_content(
        self, client, app, manager_token, tmp_path, monkeypatch, draft_course
    ):
        monkeypatch.setitem(app.config, 'UPLOAD_FOLDER', str(tmp_path))
        lesson = Lesson(
            course_id=draft_course.id,
            title='Video Lesson',
            content_type='text',
            order_index=1,
        )
        db.session.add(lesson)
        db.session.commit()

        upload = client.post(
            f'/api/lessons/{lesson.id}/upload',
            headers=auth(manager_token),
            data={'file': (io.BytesIO(b'fake video'), 'intro video.mp4')},
            content_type='multipart/form-data',
        )

        assert upload.status_code == 200
        assert upload.json['file']['type'] == 'video'
        assert upload.json['lesson']['content_url'].startswith('/uploads/courses/')

        content = client.get(
            f'/api/lessons/{lesson.id}/content', headers=auth(manager_token)
        )
        assert content.status_code == 200
        assert content.data == b'fake video'

    def test_disallowed_extension_is_rejected(
        self, client, app, manager_token, tmp_path, monkeypatch, draft_course
    ):
        monkeypatch.setitem(app.config, 'UPLOAD_FOLDER', str(tmp_path))
        lesson = Lesson(
            course_id=draft_course.id,
            title='Text Lesson',
            content_type='text',
            order_index=1,
        )
        db.session.add(lesson)
        db.session.commit()

        response = client.post(
            f'/api/lessons/{lesson.id}/upload',
            headers=auth(manager_token),
            data={'file': (io.BytesIO(b'malware'), 'bad.exe')},
            content_type='multipart/form-data',
        )

        assert response.status_code == 400
        assert 'file type not allowed' in response.json['error'].lower()

    def test_path_traversal_content_url_is_rejected(
        self, client, employee_token, published_course
    ):
        lesson = published_course.lessons.order_by(Lesson.order_index).first()
        lesson.content_url = '/uploads/../../../etc/passwd'
        db.session.commit()

        response = client.get(
            f'/api/lessons/{lesson.id}/content', headers=auth(employee_token)
        )

        assert response.status_code == 404
        assert 'not found' in response.json['error'].lower()
