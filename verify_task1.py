import sys
from app import create_app
from models import db

def test_task1():
    print("Verifying Task 1: Project setup...")
    app = create_app()
    with app.app_context():
        db.create_all()
    
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    html = response.data.decode("utf-8")
    assert "EyeCare" in html, "EyeCare brand not found in home page"
    assert "AI screening aid, not a medical diagnosis" in html, "Disclaimer missing in home page"
    print("SUCCESS: Task 1 verification passed! Home page loaded with 200 OK and disclaimer.")

if __name__ == "__main__":
    test_task1()
