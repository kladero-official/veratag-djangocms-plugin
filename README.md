<div align="center">
  <a href="https://vera-tag.com">
    <img src="docs/images/vera-tag-wordmark.svg" alt="vera[tag]" width="250">
  </a>

  <h1>AI content disclosures, seamlessly connected to django CMS.</h1>

  <p>
    The official <strong>vera[tag] extension for django CMS</strong> by <strong>Kladero GmbH</strong>.<br>
    Synchronize disclosure data from vera[tag], manage your integration in the administration,
    and deliver language-aware AI content disclosures to your visitors.
  </p>

  <p>
    <a href="https://vera-tag.com"><strong>Explore vera[tag]</strong></a>
    &nbsp;·&nbsp;
    <a href="#getting-started"><strong>Get started</strong></a>
    &nbsp;·&nbsp;
    <a href="#build-from-source"><strong>Build from source</strong></a>
    &nbsp;·&nbsp;
    <a href="#how-it-works"><strong>How it works</strong></a>
  </p>

  <p>
    <img alt="Release 1.0.0" src="https://img.shields.io/badge/release-1.0.0-0066FF?style=flat-square">
    <img alt="django CMS 5.1.3" src="https://img.shields.io/badge/django%20CMS-5.1.3-0BBF53?style=flat-square">
    <img alt="Django 5.2" src="https://img.shields.io/badge/Django-5.2-092E20?style=flat-square&logo=django&logoColor=white">
    <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white">
    <img alt="License GPL version 2 or later" src="https://img.shields.io/badge/license-GPLv2%2B-002255?style=flat-square">
    <img alt="Source available" src="https://img.shields.io/badge/source-available-10B981?style=flat-square">
  </p>
</div>

![vera[tag] for django CMS — product overview](docs/images/veratag-django-cms-banner.png)

> **Disclosure data belongs in one place.** Manage your AI content disclosures in the vera[tag] platform; let the django CMS extension take care of synchronization and delivery on your site.

---

## At a glance

| Capability | Description |
| :-- | :-- |
| **Centralized disclosure management** | Connect each Django site to its corresponding vera[tag] channel. |
| **Automatic synchronization** | Fetch current disclosure data every 45 minutes through a management command. |
| **Optional push updates** | Receive authenticated changes from vera[tag] without waiting for the next scheduled pull. |
| **Language-aware delivery** | Use the site's language or the visitor's preferred languages, according to the configured mode and available disclosure translations. |
| **Content visibility** | Review synchronized content, disclosure-related issues and render-script status. |
| **Native administration** | General, Content, Synchronization and Settings pages, reachable from the django CMS toolbar and the Django administration, with a setup checklist. |

### Explore the admin experience

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/django-cms-general.png" alt="vera[tag] General page showing the channel and connection overview" width="100%"><br>
      <strong>01 — General</strong><br>
      <sub>Connection overview, channel information, and synchronization status.</sub>
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/django-cms-content.png" alt="vera[tag] Content page with synchronized content and disclosure information" width="100%"><br>
      <strong>02 — Content</strong><br>
      <sub>Content overview, disclosure status, and render-script information.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/django-cms-synchronization.png" alt="vera[tag] Synchronization page showing pull and push activity" width="100%"><br>
      <strong>03 — Synchronization</strong><br>
      <sub>Latest pull and push activity, with status and diagnostics.</sub>
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/django-cms-settings.png" alt="vera[tag] Settings page with extension configuration" width="100%"><br>
      <strong>04 — Settings</strong><br>
      <sub>API connection, domain verification, optional push, language preferences, and setup status.</sub>
    </td>
  </tr>
</table>

---

## Getting started

### Requirements

| For a django CMS installation | Requirement |
| :-- | :-- |
| **django CMS** | **5.1.3** |
| **Django** | **5.2** series, with the Sites framework |
| **Python** | **3.12** series |
| **Database** | The database of your django CMS site |
| **Server** | A working HTTPS site, outbound HTTPS, shell access and a scheduler such as cron |
| **Admin account** | A staff account with the `veratag_django_cms.manage_integration` permission |
| **vera[tag]** | A vera[tag] account, a django CMS channel, and an API key |
| **Channel verification** | Follow the domain-verification instructions in the vera[tag] platform |

An installed site needs neither Node.js nor Docker.

### 1. Install the extension

Install the package from PyPI into the virtual environment of your site:

```sh
python -m pip install veratag-django-cms-extension
```

Alternatively, download `veratag-djangocms-plugin-1.0.0.zip` from the [releases](https://github.com/kladero-official/veratag-djangocms-plugin/releases) and install the file:

```sh
python -m pip install veratag-djangocms-plugin-1.0.0.zip
```

Or install a published Git tag:

```sh
python -m pip install 'git+https://github.com/kladero-official/veratag-djangocms-plugin.git@v1.0.0'
```

### 2. Prepare the server (one-time)

A Django app does not change your project settings or register system jobs by itself.

| Step | What to do |
| :-- | :-- |
| **App and middleware** | Add the app to `INSTALLED_APPS` and the middleware to `MIDDLEWARE`. |
| **Routes** | Include the extension's URLs before the django CMS catch-all. |
| **Public site domain** | Set `SITE_ID` and the domain of the Django site to your public host name. |
| **Encryption key** | Set the environment variable `VERATAG_ENCRYPTION_KEY` for every Django process. |
| **Render-script cache** | Set `VERATAG_RENDER_CACHE_ROOT` to a private writable directory. |
| **Database and static files** | Run `migrate` and `collectstatic`. |
| **Scheduled synchronization** | Run `veratag_tick` every minute. |
| **Page caching** | Do not serve disclosed pages from a cache that ignores updates or the visitor's language. |

**Settings.** Place the middleware after Django's locale middleware, and after (inside) any response compression middleware:

```python
INSTALLED_APPS += ["veratag_django_cms"]
MIDDLEWARE += ["veratag_django_cms.middleware.DisclosureInjectionMiddleware"]
VERATAG_RENDER_CACHE_ROOT = "/var/lib/your-site/veratag-renderers"
```

The cache directory must be an absolute path outside your static and media folders, persistent across deployments and writable by the Django service user.

**Routes.** Add these before the django CMS URL patterns:

```python
from django.urls import include, path

urlpatterns = [
    path("", include("veratag_django_cms.urls")),
    # ... your admin and django CMS routes
]
```

**Encryption key.** Generate it once:

```sh
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Keep it in your secret manager, out of version control, and include it in your backups: stored credentials cannot be decrypted without it.

**Database and static files.**

```sh
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
```

**Scheduled synchronization.** Run the command every minute as the Django service user, with the same environment and settings as the site:

```cron
* * * * * cd /path/to/site && VERATAG_ENCRYPTION_KEY=your-key /path/to/venv/bin/python manage.py veratag_tick
```

The command pulls from vera[tag] only when a pull is due, every 45 minutes.

### 3. Connect your vera[tag] channel

1. Open **vera[tag]** from the django CMS toolbar or the Django administration.
2. Follow the connection instructions in the [vera[tag] platform](https://vera-tag.com) to obtain the API key for your channel.
3. Complete domain verification under **Settings** as instructed by the platform. The extension serves the verification file at `/.well-known/veratag-verify-<token>.txt`, which must be reachable from outside.
4. Save the API key under **Settings**. Saving the key starts the first pull synchronization.
5. Check **General** or **Synchronization** to confirm that the first pull succeeded.

The **django CMS extension setup** checklist in **Settings** reports the current state:

| Check | Turns to *Done* when |
| :-- | :-- |
| **Public Django Site domain** | The domain of the Django site is your own and matches the host you are using. |
| **Credential encryption secret** | The key is valid and decrypts the stored credentials. |
| **Private render-script cache** | The cache directory exists and Django can write to it. **Recheck server setup** creates it if its parent folder is writable. |
| **Recurring synchronization command** | `veratag_tick` ran within the last two minutes. |
| **Push Authorization header** | Listed only while push is enabled: an authenticated request has arrived with its `Authorization` header. |

### 4. Choose your synchronization setup

**Pull synchronization is the standard connection mechanism.** It runs when you save the API key, when you start it manually, and every 45 minutes through the scheduled command.

For more immediate updates, you can **optionally configure push synchronization** in Settings. The platform then sends authenticated updates to `POST /veratag/v1/push-api/receive`. If you run a reverse proxy, make sure it passes the `Authorization` header on unchanged.

<details>
<summary><strong>Testing header forwarding before the first push</strong></summary>

In a signed-in administrator session, send `POST` to `/admin/veratag_django_cms/integrationstate/integration/api/host-setup/probe-authorization` with `Content-Type: application/json`, the CSRF header and the body `{}`. The response contains a one-time `probeToken` and a `url`. Within five minutes, send `GET` to that URL with `Authorization: Bearer <probeToken>`. Status 204 means the header arrived; 401 means it did not.

</details>

### 5. Choose the disclosure language

After the first successful synchronization, **Settings** offers the visitor disclosure language:

- **Visitor-preferred:** follow the languages of the visitor's browser.
- **Site-preferred:** use the language Django selected for the request.

In both cases the configured fallback language is used when no suitable translation is available.

### 6. Review the result

Use the **Content** page to review synchronized content, disclosure state and render scripts. On your public pages, the middleware supplies the disclosure data registered for a page's address, and the vera[tag] render script draws the disclosures for visitors. Pages in django CMS edit or preview mode are left unchanged.

![Example of a vera[tag] disclosure displayed on a django CMS site](docs/images/django-cms-frontend.png)

If nothing appears, check on the **Content** page that the page URL matches, including the host name, and that the render script was fetched successfully. To inspect the result in the page source, look for the `application/json` element with the id `disclosure-data`.

---

## How it works

The extension connects your site to the matching vera[tag] channel. Disclosure information is managed in the vera[tag] platform, synchronized into your database, and used to render the relevant disclosures for visitors.

```mermaid
flowchart TD
    A["vera[tag] platform<br/>Channel & disclosure configuration"]
    B["Scheduled pull<br/>veratag_tick → vera[tag]"]
    C["Optional authenticated push<br/>vera[tag] → django CMS"]
    D["django CMS extension<br/>Disclosures in your database"]
    E["Page request<br/>Match address & language"]
    F["Frontend renderer<br/>Visitor-facing disclosures"]

    A --> B
    A --> C
    B --> D
    C --> D
    D --> E
    E --> F

    classDef platform fill:#002255,color:#fff,stroke:#002255;
    classDef process fill:#F0F6FF,color:#002255,stroke:#99C2FF;
    classDef output fill:#0066FF,color:#fff,stroke:#0066FF;
    class A platform;
    class B,C,D,E process;
    class F output;
```

**Behind the scenes:**

1. **Connect** — An administrator configures domain verification and saves the channel API key.
2. **Synchronize** — The management command fetches disclosure data when it is due; an optional authenticated push endpoint accepts platform-originated changes.
3. **Store** — The extension keeps disclosures and synchronization history in your database and the render scripts in its private cache.
4. **Resolve** — A middleware selects the disclosure data for the requested page and determines the language according to the configured mode.
5. **Render** — It adds the disclosure data and the render scripts, which are served from your own site, to the HTML response.

**Removing the connection** under **Settings** deletes the locally stored disclosures, credentials, settings and render scripts of the site; if the platform cannot confirm the removal of the remote configuration, the administration tells you. To remove the extension's tables as well, run `python manage.py migrate veratag_django_cms zero` before you uninstall the package.

For further implementation detail, inspect [`veratag_django_cms/`](veratag_django_cms/).

---

## Built for transparency

This repository contains the **readable Python implementation**, the **React/TypeScript admin UI source**, the **compiled assets**, the **public release builder**, and a **version-locked npm dependency graph**.

| What you can inspect | Where |
| :-- | :-- |
| Django app, middleware, API and management command | [`veratag_django_cms/`](veratag_django_cms/) |
| Pull, push and render-script cache | [`veratag_django_cms/synchronization/`](veratag_django_cms/synchronization/) |
| Page matching, language selection and payload | [`veratag_django_cms/serving/`](veratag_django_cms/serving/) |
| React admin UI and styles | [`src/ui/admin/`](src/ui/admin/) |
| Python package metadata | [`pyproject.toml`](pyproject.toml) · [`PYPI.md`](PYPI.md) |
| Public, standalone ZIP builder | [`scripts/build-zip-release.mjs`](scripts/build-zip-release.mjs) |
| Third-party dependencies and licenses | [`package-lock.json`](package-lock.json) · [`THIRD_PARTY_NOTICES.txt`](THIRD_PARTY_NOTICES.txt) |

### Security and service boundaries

- The extension communicates with the vera[tag] backend over **HTTPS**, at an address fixed when the release is built.
- The API key and the push credential are stored **encrypted** with your `VERATAG_ENCRYPTION_KEY`. Protect that key, your database and their backups.
- Admin requests require a signed-in staff member with the integration permission and Django's CSRF protection. The push receiver uses a separate credential check and an explicit enable switch.
- The extension serves a **publicly reachable verification file** so the platform can verify continued site control.
- Render scripts are kept in a private directory outside your public folders and delivered from your own site.
- An active connection requires the external vera[tag] service. It is **not** a standalone disclosure-management platform.

> **Handling credentials:** Never put real API keys, push secrets, verification tokens, encryption keys, or personal information in screenshots, GitHub issues, pull requests, or example configuration files.

Before deploying, also review the applicable vera[tag] service terms and privacy documentation provided by Kladero GmbH.

---

## Build from source

Want to verify the public source or create your own release ZIP? The repository includes everything needed for the **public release build**.

### Prerequisites

- **Node.js 22.13 or a newer 22.x release, or Node.js 24 or newer**, with npm
- An internet connection for the initial npm dependency installation

The ZIP build needs neither Python nor Docker.

### Build commands

```bash
# Install the exact dependencies from package-lock.json
npm ci

# Optional: lint the React/TypeScript admin UI
npm run lint:ui

# Compile the admin UI and create the release ZIP
npm run zip:release
```

**Output**

```text
dist/
└── veratag-djangocms-plugin-<version>.zip
```

<details>
<summary><strong>What's inside the generated ZIP?</strong></summary>

The ZIP is an installable Python source package:

```text
pyproject.toml
PYPI.md
README.md
veratag_django_cms/       # app, migrations, templates and compiled static files
LICENSE
TRADEMARKS.md
THIRD_PARTY_NOTICES.txt
```

</details>

<details>
<summary><strong>How reproducible is the release build?</strong></summary>

- `npm ci` installs dependency versions locked in `package-lock.json`.
- The Node.js ZIP writer uses a fixed entry order and fixed timestamps.
- Vite output can still vary with the Node/npm version, operating system, or toolchain environment. Match the original build environment when comparing release hashes.

</details>

### Repository map

```text
.
├── assets/                      # Brand assets, icons, fonts + compiled admin UI
├── docs/                        # Changelog and README images
├── scripts/                     # Standalone public release builder
├── src/ui/admin/                # React + TypeScript + Vite
├── veratag_django_cms/          # Django app for django CMS
├── pyproject.toml               # Python package metadata
├── PYPI.md                      # Package description
├── package.json                 # Build scripts and release version
├── package-lock.json            # Locked npm dependency graph
├── LICENSE
├── TRADEMARKS.md
└── THIRD_PARTY_NOTICES.txt
```

---

## FAQ

<details>
<summary><strong>Is a vera[tag] account required?</strong></summary>

Yes. The extension connects a site to a channel on the external vera[tag] platform. You need the relevant channel and API key to synchronize disclosures.

</details>

<details>
<summary><strong>Do I need to enable push synchronization?</strong></summary>

No. Pull synchronization runs independently. Push synchronization is an optional mechanism for receiving platform changes more directly.

</details>

<details>
<summary><strong>Do disclosures update automatically?</strong></summary>

Yes, once the scheduled command is in place. The extension pulls the disclosures every 45 minutes.

</details>

<details>
<summary><strong>Why are some disclosures not shown?</strong></summary>

A disclosure appears only when it is mapped to the current page address and has a usable configuration, a suitable translation and a cached render script. The **Content** page shows the state of each item.

</details>

<details>
<summary><strong>Does my server need Node.js or Docker?</strong></summary>

No. The admin UI ships already compiled. Node.js is only needed to rebuild it from source.

</details>

<details>
<summary><strong>What happens if my extension version is no longer supported?</strong></summary>

The admin UI checks compatibility with the vera[tag] backend. When the backend reports an unsupported version, the extension shows an update-required screen instead of the normal pages.

</details>

---

## Contributing and reporting issues

Source transparency is an important part of vera[tag]. You can inspect the implementation, reproduce the release build, and use this repository to discuss code-level issues or potential improvements. Please [open an issue](https://github.com/kladero-official/veratag-djangocms-plugin/issues) for bug reports. See [`docs/CHANGELOG.md`](docs/CHANGELOG.md) for release notes.

For a useful report, include your django CMS, Django and Python versions, the vera[tag] extension version, the affected screen or feature, and steps to reproduce the problem. **Redact all credentials and personal data.**

**Security issues:** Please report suspected vulnerabilities privately to Kladero GmbH through the [official company website](https://kladero.com), rather than publicly disclosing exploit details in an issue.

## Licensing and trademarks

Copyright © 2026 Kladero GmbH.

The extension is published under the **GNU General Public License, version 2 or later**. See [`LICENSE`](LICENSE) for the complete license text. django CMS and Django are separate products with their own licenses.

Additional details:

- [`THIRD_PARTY_NOTICES.txt`](THIRD_PARTY_NOTICES.txt) lists relevant third-party components and their licenses.
- [`TRADEMARKS.md`](TRADEMARKS.md) explains the trademark and branding status of **vera[tag]** and **Kladero**.
- The extension is an integration with the separately operated vera[tag] service. Publishing the extension source does not mean that the service itself is part of this repository.

---

<div align="center">
  <img src="docs/images/vera-tag-wordmark.svg" alt="vera[tag]" width="155">
  <p><strong>Content transparency, connected.</strong></p>
  <p>
    Developed and maintained by <a href="https://kladero.com"><strong>Kladero GmbH</strong></a>.<br>
    <a href="https://vera-tag.com">vera-tag.com</a>
  </p>
</div>
