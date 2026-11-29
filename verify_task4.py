import sys
from app import create_app
from models import db, Hospital, Procedure, HospitalProcedure

def test_task4():
    print("Verifying Task 4: Hospital directory and price comparison...")
    app = create_app()
    app.config["TESTING"] = True

    client = app.test_client()

    # 1. Check /hospitals
    res = client.get("/hospitals")
    assert res.status_code == 200
    html = res.data.decode("utf-8")
    assert "Verified Eye Hospitals" in html
    assert "Sample prices for demo" in html

    # 2. Check city filter
    res_bengaluru = client.get("/hospitals?city=Bengaluru")
    assert res_bengaluru.status_code == 200
    html_bengaluru = res_bengaluru.data.decode("utf-8")
    assert "Bengaluru" in html_bengaluru
    assert "Chennai" not in html_bengaluru or "Cathedral Road" not in html_bengaluru

    # 3. Check hospital detail
    with app.app_context():
        h1 = Hospital.query.filter_by(approved=1).first()
        h1_id = h1.id
        p1 = Procedure.query.first()
        p1_id = p1.id

    res_detail = client.get(f"/hospitals/{h1_id}")
    assert res_detail.status_code == 200
    html_detail = res_detail.data.decode("utf-8")
    import html
    assert h1.name in html.unescape(html_detail)
    assert "Sample prices for demo" in html_detail

    # 4. Check /compare
    res_compare = client.get(f"/compare?procedure={p1_id}")
    assert res_compare.status_code == 200
    html_compare = res_compare.data.decode("utf-8")
    assert "Price Comparison Chart" in html_compare
    assert "table-cheapest" in html_compare
    assert "Lowest Price" in html_compare
    assert "Sample prices for demo" in html_compare

    print("SUCCESS: Task 4 verification passed! Hospital directory, filters, detail view, price comparison with lowest price highlight and demo disclaimer verified.")

if __name__ == "__main__":
    test_task4()
