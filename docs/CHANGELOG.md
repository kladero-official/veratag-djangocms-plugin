# Changelog

All notable changes to the vera[tag] extension for django CMS are documented in this file. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-04

Initial release of the vera[tag] extension for django CMS.

### Added

- A **vera[tag]** administration reachable from the django CMS toolbar and the Django administration, with General, Content, Synchronization and Settings pages and its own permission.
- Domain verification through a verification file served by the extension.
- Pull synchronization when the API key is saved, on request, and every 45 minutes through the `veratag_tick` management command.
- Optional authenticated push synchronization.
- Language-aware disclosures, following either the site language or the visitor's browser languages, with a configured fallback.
- A private cache of the render scripts, served from your own site.
- Separate connections, settings and disclosures for each Django site.
- A **django CMS extension setup** checklist for the public site domain, the encryption key, the render-script cache, the recurring synchronization and, while push is enabled, the push authorization header.
- Removal of the connection, which deletes the locally stored disclosures, credentials, settings and render scripts of the site.
- Encrypted storage of the API key and the push credential.

It requires django CMS 5.1.3, Django 5.2 and Python 3.12.
