import app as portal

def make_client(tmp_path):
    portal.DB = str(tmp_path / "test.db")
    portal.init_db()
    return portal.app.test_client()

def test_home_loads(tmp_path):
    assert make_client(tmp_path).get("/").status_code == 200

def test_register_and_apply(tmp_path):
    c = make_client(tmp_path)
    c.post("/register", data=dict(name="Test", email="t@test.com", password="x12345",
                                  cgpa="8.52", backlogs="0", branch="DS"))
    r = c.post("/apply/1", follow_redirects=True)
    assert b"Applied" in r.data

def test_ineligible_student_cannot_apply(tmp_path):
    c = make_client(tmp_path)
    c.post("/register", data=dict(name="Low", email="l@test.com", password="x12345",
                                  cgpa="6.0", backlogs="3", branch="DS"))
    r = c.post("/apply/1", follow_redirects=True)
    assert b"not eligible" in r.data

def test_eligible_student_gets_alert(tmp_path):
    c = make_client(tmp_path)
    c.post("/register", data=dict(name="Test", email="a@test.com", password="x12345",
                                  cgpa="8.52", backlogs="0", branch="DS"))
    c.post("/admin/add-drive", data=dict(company="NewCo", role="SDE", min_cgpa="7.0",
                                         max_backlogs="0", package_lpa="10", deadline="2027-02-01"))
    r = c.get("/notifications")
    assert b"NewCo" in r.data
