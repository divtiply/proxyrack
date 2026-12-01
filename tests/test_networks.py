import pytest

from proxyrack_cli.networks import NETWORKS, get_network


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


def test_mobile_uses_port_9000():
    assert NETWORKS["mobile"].port == 9000
    assert NETWORKS["unmetered"].port == 10000


def test_get_network_unknown_key_raises():
    with pytest.raises(KeyError):
        get_network("nope")
