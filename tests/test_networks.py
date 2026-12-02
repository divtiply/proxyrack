from proxyrack.networks import NETWORKS


def test_registry_has_documented_networks():
    assert set(NETWORKS) == {
        "unmetered",
        "premium",
        "private",
        "usa-rotating",
        "global-rotating",
        "usa-static",
        "mobile",
    }


def test_mobile_uses_port_10000():
    assert NETWORKS["mobile"].port == 10000
    assert NETWORKS["unmetered"].port == 10000
