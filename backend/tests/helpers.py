USER = {"email": "anna@example.com", "username": "anna", "password": "Sport-Example-73"}
OTHER_USER = {
    "email": "ivan@example.com",
    "username": "ivan",
    "password": "Sport-Example-82",
}


def register_headers(client, user):
    response = client.post("/api/auth/register", json=user)
    assert response.status_code == 201, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def create_plan(client, headers, exercise_id, target_sets=2, target_reps=8):
    body = {
        "name": "Силовая тренировка",
        "description": "Тестовый план",
        "exercises": [
            {
                "exercise_id": exercise_id,
                "target_sets": target_sets,
                "target_reps": target_reps,
            }
        ],
    }
    response = client.post("/api/plans", headers=headers, json=body)
    assert response.status_code == 201, response.text
    return response.json()


def create_workout(client, headers, plan_id, date=None):
    body = {"plan_id": plan_id}
    if date is not None:
        body["date"] = date
    response = client.post("/api/workouts", headers=headers, json=body)
    assert response.status_code == 201, response.text
    return response.json()


def set_path(workout, index=0):
    set_id = workout["sets"][index]["id"]
    return f"/api/workouts/{workout['id']}/sets/{set_id}"


def patch_set(client, headers, workout, index=0, **changes):
    response = client.patch(set_path(workout, index), headers=headers, json=changes)
    assert response.status_code == 200, response.text
    return response.json()


def complete_all_sets(client, headers, workout):
    for item in workout["sets"]:
        path = f"/api/workouts/{workout['id']}/sets/{item['id']}"
        response = client.patch(path, headers=headers, json={"status": "done"})
        assert response.status_code == 200, response.text
