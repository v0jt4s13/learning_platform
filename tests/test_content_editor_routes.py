from __future__ import annotations

import json

import pytest

from app import create_app
from app.extensions import db


@pytest.fixture()
def content_editor_app(monkeypatch, tmp_path):
    monkeypatch.setenv("DB_URL", "sqlite:///:memory:")
    monkeypatch.setenv("CONTENT_PROJECTS_DIR", str(tmp_path / "content-projects"))

    app = create_app()
    app.config.update(TESTING=True, TRANSLATION_PROVIDER="mock")

    with app.app_context():
        db.drop_all()
        db.create_all()

    return app, tmp_path / "content-projects"


def test_projects_mobile_renders_titles_and_trimmed_content(content_editor_app):
    app, projects_root = content_editor_app
    project_dir = projects_root / "projekt-testowy"
    project_dir.mkdir(parents=True, exist_ok=True)

    project_payload = {
        "title": "Projekt testowy",
        "slug": "projekt-testowy",
        "created_at": "2026-06-22T10:15:00",
        "content_pieces": [
            {
                "id": "piece-1",
                "title": "Wstep",
                "raw_content": "Pelny tekst",
                "trimmed_content": "Fragment do pokazania",
                "unused_raw": "",
                "trim_start": 0,
                "trim_end": 20,
                "created_at": "2026-06-22T10:15:00",
                "updated_at": "2026-06-22T10:15:00",
            },
            {
                "id": "piece-2",
                "title": "Podsumowanie",
                "raw_content": "Drugi pelny tekst",
                "trimmed_content": "Drugi fragment do pokazania",
                "unused_raw": "",
                "trim_start": 0,
                "trim_end": 24,
                "created_at": "2026-06-22T10:25:00",
                "updated_at": "2026-06-22T10:25:00",
            },
        ],
    }
    (project_dir / "project.json").write_text(
        json.dumps(project_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    client = app.test_client()
    response = client.get("/editor/mobile/")

    assert response.status_code == 200

    body = response.get_data(as_text=True)
    assert "Projekt testowy" in body
    assert "Wybierz tytuł fragmentu" in body
    assert "Wstep" in body
    assert "Podsumowanie" in body
    assert "Fragment do pokazania" in body
    assert "Drugi fragment do pokazania" in body
    assert "Wybierz fragment z menu" in body
    assert "Zaznacz cały tekst" in body
    assert "data-select-piece-btn" in body


def test_projects_list_contains_current_project_mobile_link(content_editor_app):
    app, projects_root = content_editor_app
    project_dir = projects_root / "projekt-z-linkiem"
    project_dir.mkdir(parents=True, exist_ok=True)

    project_payload = {
        "title": "Projekt z linkiem",
        "slug": "projekt-z-linkiem",
        "created_at": "2026-06-22T11:00:00",
        "content_pieces": [],
    }
    (project_dir / "project.json").write_text(
        json.dumps(project_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    client = app.test_client()
    response = client.get("/editor/")

    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert '/editor/projekt-z-linkiem/mobile/' in body
    assert 'id="theme-toggle"' in body
    assert "learning-center-theme" in body


def test_project_mobile_renders_only_selected_project(content_editor_app):
    app, projects_root = content_editor_app
    first_dir = projects_root / "pierwszy-projekt"
    second_dir = projects_root / "drugi-projekt"
    first_dir.mkdir(parents=True, exist_ok=True)
    second_dir.mkdir(parents=True, exist_ok=True)

    first_payload = {
        "title": "Pierwszy projekt",
        "slug": "pierwszy-projekt",
        "created_at": "2026-06-22T11:10:00",
        "content_pieces": [
            {
                "id": "piece-1",
                "title": "Pierwszy tytul",
                "raw_content": "A",
                "trimmed_content": "Pierwszy fragment",
                "unused_raw": "",
                "trim_start": 0,
                "trim_end": 17,
                "created_at": "2026-06-22T11:10:00",
                "updated_at": "2026-06-22T11:10:00",
            }
        ],
    }
    second_payload = {
        "title": "Drugi projekt",
        "slug": "drugi-projekt",
        "created_at": "2026-06-22T11:20:00",
        "content_pieces": [
            {
                "id": "piece-2",
                "title": "Drugi tytul",
                "raw_content": "B",
                "trimmed_content": "Drugi fragment",
                "unused_raw": "",
                "trim_start": 0,
                "trim_end": 14,
                "created_at": "2026-06-22T11:20:00",
                "updated_at": "2026-06-22T11:20:00",
            }
        ],
    }

    (first_dir / "project.json").write_text(
        json.dumps(first_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (second_dir / "project.json").write_text(
        json.dumps(second_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    client = app.test_client()
    response = client.get("/editor/drugi-projekt/mobile/")

    assert response.status_code == 200

    body = response.get_data(as_text=True)
    assert "Drugi projekt" in body
    assert "Drugi tytul" in body
    assert "Drugi fragment" in body
    assert "Pierwszy projekt" not in body
    assert "Pierwszy fragment" not in body
