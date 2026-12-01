# Proxyrack CLI

Single context for a Python API wrapper and CLI client for the Proxyrack proxy service.

## Language

### Proxying

**Network**:
A proxy product endpoint (host plus default port) such as `unmetered.residential.proxyrack.net:10000`, selected by subscription type.
_Avoid_: product, plan, endpoint (when unqualified)

**Port**:
A numbered access point on a **Network**; either a **Random Port** or a **Sticky Port**.

**Random Port**:
A **Port** that assigns a fresh proxy IP per connection, with no session; an HTTP Keep-Alive connection keeps one proxy IP for all its requests, and the next connection gets a new one. Port 9000 on **Networks** that offer random ports.

**Sticky Port**:
A **Port** whose requests stay bound to one proxy IP for the life of a **Sticky Session**; sticky ports start at 10000 and go up, and the count depends on the subscription.

**Rotation**:
The scheduled replacement of a **Sticky Port**'s proxy IP; the interval is configurable, with a 3-minute minimum and no maximum. Private IPs rotate too — exclusive does not mean static; a **Sticky Session** pins one IP for its lifetime instead.
_Avoid_: IP cycling, auto-replace (a different mechanism)

**Sticky Session**:
A time-limited binding between a **Sticky Port** and one proxy IP, with configurable TTL and request parameters (geo-targeting, timeout, auto-replace).

**Session Name**:
A user-chosen identifier for one of several sessions sharing a **Sticky Port**; the **Proxy-Control API** reports it as the session `id`, falling back to the port number when no name was given.

**Release**:
Ending a **Sticky Session** early, freeing the **Port**; rate-limited per hour per account.

**Proxy ID**:
An identifier of one specific proxy (a known exit) in the pool, reported by usage stats and session details; a connection can be pinned to it via the `proxyId` request parameter or an **Exit IP**.
_Avoid_: proxy hash, node ID

**Exit IP**:
The IP address a request leaves the pool from, reported by usage stats; a connection can be pinned to a known exit via the `proxyIp` request parameter or a **Proxy ID**.
_Avoid_: proxy IP, outbound IP

**Thread Usage**:
The number of connections currently open from the account, as seen by Proxyrack.
_Avoid_: concurrent (as a noun), threads

### Geo-targeting

**Geo-Targeting**:
Restricting proxy exits to a chosen **Country Code**, City, or ISP via request parameters; the proxy pool's available geo values are queryable through the **Proxy-Control API**.
_Avoid_: region, locale

**Category**:
The product family of a **Network** — residential or datacenter; mobile endpoints are grouped under residential.

**Network Availability**:
Whether the account's subscription grants access to a **Network**; without access, requests through it are rejected as unauthenticated.

**Country Code**:
The two-letter country abbreviation (for example `US`) used by the **Geo-Targeting** endpoints and parameters.
_Avoid_: country (when referring to the code), ISO code

### Credentials

**API Key**:
The account credential used as the proxy password in proxy authentication. An account may hold several active keys.
_Avoid_: password (when unqualified), token

**Temporary Password**:
A short-lived generated credential for proxy authentication, carrying a label and an expiry time.
_Avoid_: temp key, temporary API key

**IP Whitelist**:
A Proxyrack-side list of client IP addresses allowed to use the account's proxies without username or **API Key** authentication; entries carry a label and an expiration, managed through the **Proxy-Control API**.
_Avoid_: ACL, allowed IPs

### API surfaces

**Proxy-Control API**:
Commands sent to `api.proxyrack.net` through the proxy tunnel itself, authenticated with proxy credentials; covers sessions, releases, thread usage, stats, and temporary passwords.
_Avoid_: REST API, v1-beta

**Account API**:
The direct HTTPS API at `app.proxyrack.com/api/u`, authenticated with account username and **API Key** headers; manages sub-users and shared access.

### Account management

**Profile**:
A saved set of CLI credentials (username and **API Key**, optionally a default **Network**) representing one Proxyrack account on this machine.
_Avoid_: account (when talking about CLI-side switching), identity

**Sub-User**:
An account created under the main account, granted selected access to services.

**Shared Access**:
A grant of a **Service**'s units (and, for non-data services, speed) to a **Sub-User**.

**Service**:
A subscription resource with a public identifier (for example `s-d5b20376-...`) whose capacity can be shared.
_Avoid_: subscription (when sharing capacity)
