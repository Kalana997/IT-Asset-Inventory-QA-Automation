from playwright.sync_api import expect


def test_search_by_serial(admin):
    """TC-SRC-01: Searching a full serial number returns only that asset"""
    admin.search("CPU-100232")
    expect(admin.rows).to_have_count(1)
    expect(admin.result_count).to_have_text("1 asset found")
    assert admin.serials() == ["CPU-100232"]


def test_search_is_not_case_sensitive(admin):
    """TC-SRC-02: Search ignores capital letters ('dell' finds Dell assets)"""
    admin.search("dell")
    expect(admin.rows).to_have_count(2)
    assert set(admin.column("cell-brand")) == {"Dell"}


def test_partial_search(admin):
    """TC-SRC-03: Part of a serial ('MON-') finds all matching monitors"""
    admin.search("MON-")
    expect(admin.rows).to_have_count(2)
    assert all(s.startswith("MON-") for s in admin.serials())


def test_filter_by_type(admin):
    """TC-SRC-04: Type filter 'Monitor' shows only monitors"""
    admin.search("", asset_type="Monitor")
    expect(admin.rows).to_have_count(2)
    assert set(admin.column("cell-type")) == {"Monitor"}


def test_search_and_filter_together(admin):
    """TC-SRC-05: Search 'Dell' + type 'CPU' returns only Dell CPUs"""
    admin.search("Dell", asset_type="CPU")
    expect(admin.rows).to_have_count(1)
    assert admin.serials() == ["CPU-100231"]


def test_no_results_message(admin):
    """TC-SRC-06: A search with no matches shows a clear empty message"""
    admin.search("XYZ-NOT-FOUND")
    expect(admin.rows).to_have_count(0)
    expect(admin.empty_state).to_have_text("No assets match your search.")
    expect(admin.result_count).to_have_text("0 assets found")


def test_search_term_kept_in_box(admin):
    """TC-SRC-07: The search text stays in the box after searching"""
    admin.search("Lenovo")
    expect(admin.search_input).to_have_value("Lenovo")
