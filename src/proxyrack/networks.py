from dataclasses import dataclass


@dataclass(frozen=True)
class Network:
    key: str
    host: str
    port: int
    label: str
    category: str = "residential"


CATEGORY_ORDER = ("residential", "datacenter")


NETWORKS: dict[str, Network] = {
    network.key: network
    for network in (
        Network("unmetered", "unmetered.residential.proxyrack.net", 10000, "Unlimited Residential"),
        Network("premium", "premium.residential.proxyrack.net", 10000, "Premium Residential"),
        Network("private", "private.residential.proxyrack.net", 10000, "Private Residential"),
        Network(
            "usa-rotating",
            "usa.rotating.proxyrack.net",
            10000,
            "USA Rotating Datacenter",
            "datacenter",
        ),
        Network(
            "global-rotating",
            "global.rotating.proxyrack.net",
            10000,
            "Global Rotating Datacenter",
            "datacenter",
        ),
        Network(
            "usa-static", "usa.static.proxyrack.net", 10000, "Static USA Datacenter", "datacenter"
        ),
        Network("mobile", "mobile.residential.proxyrack.net", 10000, "Mobile"),
    )
}


def sorted_networks() -> list[Network]:
    rank = {category: index for index, category in enumerate(CATEGORY_ORDER)}
    return sorted(NETWORKS.values(), key=lambda network: (rank[network.category], network.key))


def get_network(key: str) -> Network:
    network = NETWORKS.get(key)
    if network is None:
        known = ", ".join(sorted(NETWORKS))
        raise KeyError(f"unknown network {key!r}; known networks: {known}")
    return network
