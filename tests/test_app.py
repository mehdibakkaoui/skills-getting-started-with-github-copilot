from copy import deepcopy
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def client():
    original_activities = deepcopy(activities)
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        activities.clear()
        activities.update(original_activities)


def test_root_redirects_to_activity_page(client):
    # Arrange
    path = "/"

    # Act
    response = client.get(path, follow_redirects=False)

    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_activity_data(client):
    # Arrange
    expected_activity = activities["Chess Club"]

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json()["Chess Club"] == expected_activity


def test_signup_adds_participant(client):
    # Arrange
    activity_name = "Soccer Team"
    email = "student@example.edu"
    signup_path = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = client.post(signup_path, params={"email": email})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Signed up {email} for {activity_name}"}
    assert email in activities[activity_name]["participants"]


def test_signup_rejects_duplicate_participant(client):
    # Arrange
    activity_name = "Soccer Team"
    email = "student@example.edu"
    activities[activity_name]["participants"].append(email)
    signup_path = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = client.post(signup_path, params={"email": email})

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student is already signed up for this activity"
    assert activities[activity_name]["participants"].count(email) == 1


def test_signup_rejects_unknown_activity(client):
    # Arrange
    activity_name = "Unknown Activity"
    signup_path = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = client.post(signup_path, params={"email": "student@example.edu"})

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_removes_all_matching_participant_entries(client):
    # Arrange
    activity_name = "Soccer Team"
    email = "student@example.edu"
    other_email = "other@example.edu"
    activities[activity_name]["participants"] = [email, other_email, email]
    signup_path = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = client.delete(signup_path, params={"email": email})

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": f"Unregistered {email} from {activity_name}"}
    assert activities[activity_name]["participants"] == [other_email]


def test_unregister_rejects_missing_participant(client):
    # Arrange
    activity_name = "Soccer Team"
    signup_path = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = client.delete(signup_path, params={"email": "student@example.edu"})

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"


def test_unregister_rejects_unknown_activity(client):
    # Arrange
    activity_name = "Unknown Activity"
    signup_path = f"/activities/{quote(activity_name, safe='')}/signup"

    # Act
    response = client.delete(signup_path, params={"email": "student@example.edu"})

    # Assert
    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"
