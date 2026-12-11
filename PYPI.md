# vera[tag] for django CMS

The official [vera[tag]](https://vera-tag.com) extension for django CMS by [Kladero GmbH](https://kladero.com). It synchronizes disclosure data from the vera[tag] platform and delivers language-aware AI content disclosures to the visitors of your django CMS site.

## Features

- Connect a django CMS site to its vera[tag] channel and verify the domain.
- Pull disclosure data every 45 minutes through a management command, with optional authenticated push updates.
- Show disclosures in the site's language or the visitor's preferred language, with a configured fallback.
- Review content, issues and render scripts on dedicated pages in the administration.
- Serve the render scripts from your own site.

## Requirements

- django CMS 5.1.3, Django 5.2 and Python 3.12
- A working HTTPS site and a scheduler such as cron
- A vera[tag] account, a django CMS channel and an API key

## Installation

Install the package into the virtual environment of your django CMS site:

```sh
python -m pip install veratag-django-cms-extension
```

Setup also requires changes to your Django settings and URL configuration, database migrations and a scheduled command. Follow the [setup guide](https://github.com/kladero-official/veratag-djangocms-plugin#getting-started).

## Links

- [Source code](https://github.com/kladero-official/veratag-djangocms-plugin)
- [Release notes](https://github.com/kladero-official/veratag-djangocms-plugin/blob/main/docs/CHANGELOG.md)
- [Issues](https://github.com/kladero-official/veratag-djangocms-plugin/issues)

## License

Copyright © 2026 Kladero GmbH. Published under the GNU General Public License, version 2 or later. The extension requires the separately operated vera[tag] service.
