from pydantic import BaseModel, ConfigDict, Field


class _ApiModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")


class ProxyInfo(_ApiModel):
    online: bool | None = None
    id: str | None = None
    ip: str | None = None
    country: str | None = None
    city: str | None = None
    isp: str | None = None


class StickySession(_ApiModel):
    id: str | None = None
    port: int | None = None
    expire_time: str | None = Field(default=None, alias="expireTime")
    request_params: dict = Field(default_factory=dict, alias="requestParams")
    proxy: ProxyInfo | None = None

    @property
    def auto_replace(self) -> str | None:
        value = self.request_params.get("autoReplace")
        return None if value is None else str(value)

    @property
    def ttl(self) -> str | None:
        value = self.request_params.get("ttl")
        return None if value is None else str(value)

    @property
    def country(self) -> str | None:
        if self.proxy and self.proxy.country:
            return self.proxy.country
        value = self.request_params.get("country")
        return None if value is None else str(value)


class ActiveConnection(_ApiModel):
    create_time: str | None = Field(default=None, alias="createTime")
    source_addr: str | None = Field(default=None, alias="sourceAddr")
    dest_addr: str | None = Field(default=None, alias="destAddr")


class Expiration(_ApiModel):
    time: str | None = None
    seconds: int | None = None
    unix_timestamp: int | None = Field(default=None, alias="unixTimestamp")


class TemporaryPassword(_ApiModel):
    id: str | None = None
    label: str | None = None
    expiration: Expiration | None = None


class TemporaryPasswordCreated(TemporaryPassword):
    password: str | None = None


class WhitelistedIp(_ApiModel):
    id: str | None = None
    ip: str | None = None
    label: str | None = None
    expiration: Expiration | None = None


class ReleaseLimit(_ApiModel):
    count: int | None = None
    limit: int | None = None


class BandwidthLimit(_ApiModel):
    allowed: int | None = None
    usage: int | None = None


class StatsInterval(_ApiModel):
    seconds: int | None = None
    timestamp: int | None = None


class StatsFingerprint(_ApiModel):
    os_name: str | None = Field(default=None, alias="osName")


class StatsIpInfo(_ApiModel):
    ip: str | None = None
    proxy_id: str | None = Field(default=None, alias="proxyId")
    country: str | None = None
    city: str | None = None
    isp: str | None = None
    online: bool | None = None
    fingerprint: StatsFingerprint | None = None


class TransferGb(_ApiModel):
    bytes_allowed: int | None = Field(default=None, alias="bytesAllowed")
    bytes_used: int | None = Field(default=None, alias="bytesUsed")
    limit: str | None = None
    usage: str | None = None


class AccountStats(_ApiModel):
    release: ReleaseLimit | None = None
    concurrent: int | None = None
    thread_limit: int | None = Field(default=None, alias="threadLimit")
    sticky_port_limit: int | None = Field(default=None, alias="stickyPortLimit")
    dedicated_port_limit: int | None = Field(default=None, alias="dedicatedPortLimit")
    bandwidth: BandwidthLimit | None = None
    interval: StatsInterval | None = None
    ipinfo: StatsIpInfo | None = None
    transfer_gb: TransferGb | None = Field(default=None, alias="transferGB")
    request_params: dict = Field(default_factory=dict, alias="requestParams")


class SubUser(_ApiModel):
    username: str | None = None
    email: str | None = None
    first_name: str | None = Field(default=None, alias="firstName")
    last_name: str | None = Field(default=None, alias="lastName")
