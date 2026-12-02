# Attar & Fragrance

A premium Django e-commerce platform for luxury attars and concentrated fragrance oils, styled as a luxury perfume showroom in deep emerald, champagne gold, pearl ivory and rose-wine. It covers product discovery, smart filters, a Scent Finder quiz, detailed fragrance profiles, customer reviews, a wishlist, secure checkout and order tracking, all wrapped in a responsive, mobile-first design in dark, cream, white and gold.

---

## 1. Quick start

```bash
# 1. Virtual environment
python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate

# 2. Dependencies
pip install -r requirements.txt

# 3. Environment variables (optional for local development)
cp .env.example .env                 # Windows: copy .env.example .env

# 4. Database
python manage.py migrate
python manage.py seed_store          # demo collections, 14 attars, variants, reviews, photos & hero slides
python manage.py createsuperuser     # asks for EMAIL + password (no username)

# 5. Run
python manage.py runserver
```

| URL | What |
|-----|------|
| http://127.0.0.1:8000/ | Storefront |
| http://127.0.0.1:8000/admin/ | Store administration |
| http://127.0.0.1:8000/styleguide/ | Living style guide of every UI component (staff only) |

Run the test-suite with `python manage.py test`.

---

## 2. Project structure: one app per business domain

```
config/
  settings/
    base.py            shared settings (reads environment variables / .env)
    development.py     DEBUG on, console e-mail (default for manage.py)
    production.py      hardened security, WhiteNoise, manifest static files (default for wsgi/asgi)
  urls.py

core/        Home (hero slider), About, FAQ, Contact, newsletter, 404/500, style guide, HeroSlide model.
             Shared building blocks: TimeStampedModel, form renderer & StyledFormMixin,
             template tags ({% icon %}, |currency, {% rating_stars %}, {% query_transform %}…),
             global context processor.
accounts/    Custom User model (email login), UserManager, Address book, sign-up / sign-in /
             password reset / profile / addresses.
catalog/     Category, Product, ProductVariant, ProductMedia, NoteFamily, Note, ProductNote (pyramid),
             product querysets, shop filters,
             live search, quick view, Scent Finder recommendation engine, seed_store command.
cart/        Session-based shopping bag (no table needed) with stock-aware quantities + AJAX API.
wishlist/    Guests save to the session, members to the database; merged automatically on login.
reviews/     Verified-buyer reviews with validated photo/video uploads (ReviewMedia), lightbox gallery.
orders/      Checkout (optional account creation), stock-safe order creation (row locking), order
             history, tracking, private guest order links, guest-order claiming, status e-mails.
offers/      Combo offers (bundle discounts) evaluated in the bag and at checkout.
notifications/  In-account notification centre (order updates, account & review events).

templates/
  base.html                 master layout
  partials/                 header, slide-out site menu, search overlay, cart drawer,
                            quick view modal, toasts, bottom nav, footer, SVG icon sprite
  components/               reusable UI: hero_slider, product_card, carousel, card_grid, bottle_art,
                            product_media, rating_stars, breadcrumbs, pagination, page_hero,
                            section_heading, empty_state, qty_stepper, wishlist_button,
                            newsletter_form, language_switcher, forms/form.html, forms/field.html
  <app>/                    page templates per app
tools/renders/             Blender scripts that produced the demo photography
tools/note_icons.py        generator for the illustrated note / season / occasion icons
static/
  img/hero|families|editorial  banner & editorial photography
  css/base.css              design tokens, typography, buttons, forms, alerts, utilities
  css/layout.css            header, navigation, overlays/drawers, bottom nav, footer
  css/components.css        cards, badges, stars, carousel, tabs, toasts, modal, tracker…
  css/pages.css             page compositions (home, shop, product, checkout, account…)
  js/app.js                 global interactions (no dependencies)
  js/pages/*.js             home, shop, product, finder, success page scripts
```

### Custom user model (`accounts.User`)

* Extends `AbstractUser` with **`username` removed**. Customers sign in with their **email**, and matching is case-insensitive (`Jane@Mail.com` == `jane@mail.com`).
* Extra fields: `phone_number` (validated), `date_of_birth` and `accepts_marketing`.
* `UserManager` provides `create_user` and `create_superuser`.
* Helpers: `display_name`, `initials` and `default_address`.
* `Address` model: multiple addresses per customer, with exactly one default.
* `AUTH_USER_MODEL = "accounts.User"`. Always reference the user model through `settings.AUTH_USER_MODEL` or `get_user_model()`.
* `email_verified` / `email_verified_at`: set by the signed confirmation link sent at sign-up (`accounts/verification.py`, valid 3 days, tied to the address it was sent to) or by completing a password reset (both prove mailbox ownership). Changing the email in the profile resets it and sends a new link. Account pages show a "Confirm your email" banner with a resend button.
* A new password must differ from the current one (password change **and** password reset).

### Guest orders ↔ accounts (`orders/claims.py`)

Guests can always check out without an account. Their orders are linked to an account safely:

| Situation | What happens |
|-----------|--------------|
| Guest ticks **"Create an account"** at checkout (+ password) | Account is created, signed in, order and address saved, confirmation link e-mailed. Existing emails are refused with a "sign in" hint. |
| Guest uses the email of an existing **verified** account | The order is filed in that account and the owner gets a notification. |
| Customer signs in / signs up in the **same browser** | Orders placed in this session with the same email are linked immediately. |
| Customer **confirms their email** (link or password reset) | *All* earlier guest orders with that email are linked. Unverified accounts never get orders from other devices — nobody can "claim" someone else's history by registering their email. |

Guests get a **private order link** (`/orders/<number>/access/<signed token>/`, 6 months, email mixed into the signing salt so it reveals nothing) on the success page and in the confirmation e-mail. Order pages for guests use a standalone layout with "create account" / "sign in" prompts (sign-up is pre-filled with `?email=`). Tracking an order with number + email also remembers it in the browser.

### Notifications & order updates

* `notifications` app: bell icon with unread badge in the header, a slide-in drawer (loaded on open), a full page under *My account → Notifications*, and "mark all read" (AJAX with a no-JS fallback). Create one anywhere with `notifications.services.notify(user, title, body, url, kind)`.
* Changing an order's status (admin list or change form) triggers a notification **and** an e-mail (`orders/signals.py`); guests' e-mails contain their private link. Set `SITE_URL` so e-mail links are absolute.

### Reviews with photos & videos

* Only **verified buyers** can review (any non-cancelled order, or only *delivered* orders with `REVIEW_REQUIRES_DELIVERY=True`). Others see why instead of the form.
* One review per customer and product (database constraint); submitting again edits it. Double clicks are ignored, unchanged re-submits are a no-op, and pasting the same text onto several products is refused. Reviews can be deleted (with a styled confirmation).
* Up to **5 files**: JPG/PNG/WEBP photos (≤ 8 MB, ≥ 200 px) and **one** MP4/MOV/WEBM video (≤ 40 MB, ≤ 60 s). Validation in `reviews/media.py` checks the real file signature (not the extension), fully decodes images (rejects truncated files and decompression bombs), reads MP4/MOV duration from the container and refuses oversized requests before parsing. Photos are re-encoded to WEBP (max 1600 px + 480 px thumbnail), which **strips EXIF/GPS data**. Files get random names and are deleted with the review.
* Front end: drag & drop / camera picker with previews, per-file checks, remove buttons, XHR upload progress, per-field errors, character counter; a "Customer photos & videos" strip, thumbnails in each review, a swipeable **lightbox**, and a "With photos" review filter.

---

## 3. Design system

**Palette "Emerald Atelier":** deep emerald `#0A1C17` / `#0F2821` / `#1E4D40`, pearl ivory `#FAF7F1`, sand `#F2EBDF`, blush `#F1DFD8`, white, champagne gold `#CBA769` (plus a gold gradient) and a rose-wine accent `#B5495B`. Every colour, size, radius, shadow and easing is a CSS variable in `static/css/base.css` (`:root`), so you can re-theme from one place.

**Typography:** *Cormorant Garamond* (display, loaded from Google Fonts) and *Jost* (interface), with system-font fallbacks.

### Reusable components

```django
{% load core_tags %}

{# Product cards, grids, carousels #}
{% include "components/product_card.html" with product=product %}
{% include "components/card_grid.html" with products=products css="product-grid--4" %}
{% include "components/carousel.html" with products=bestsellers %}

{# Page furniture #}
{% include "components/page_hero.html" with title="Gifting" eyebrow="Curated" text="…" crumbs=crumbs %}
{% include "components/section_heading.html" with eyebrow="The edit" title="Loved by connoisseurs" link_url=url link_label="View all" %}
{% include "components/empty_state.html" with icon="bag" title="…" text="…" action_url=url action_label="Shop" %}
{% include "components/pagination.html" %}

{# Small helpers #}
{% icon 'heart' 20 %}             {# inline SVG from the sprite #}
{{ price|currency }}               {# ₹1,299 #}
{% rating_stars 4.5 28 "md" True %}
<a href="{% query_transform page=2 %}">…</a>   {# keeps active filters #}
```

**Buttons:** `.btn` combined with `--dark`, `--gold`, `--outline`, `--outline-gold`, `--outline-light`, `--white`, `--light`, `--ghost` or `--danger`. Sizes are `--sm` and `--lg`, `--block` makes a button full width, and the `is-loading` class shows a spinner.

**Forms:** Any form that inherits `core.forms.StyledFormMixin` renders in the luxury style with plain `{{ form }}` or `{{ form.field.as_field_group }}`. This goes through the project-wide `LuxeFormRenderer`, which handles labels, required markers, help text, errors, custom checkboxes and radio cards. Password fields automatically get a show/hide toggle, and `data-password-strength` adds a strength meter.

**Notifications:** Django `messages` appear automatically as animated toasts. From JavaScript, call `AF.Toast.show("Saved!", "success")`.

### Homepage hero banner (admin: **Site & content → Hero slides**)

* A full-width, full-screen slider with real photography, Ken Burns zoom, staggered text, progress-bar pagination, autoplay (pauses on hover, focus or a hidden tab), swipe and keyboard support. Each slide has a **Shop now** button.
* Each slide has a desktop image and an optional portrait **mobile image** (served with `<picture>`), light or dark text, and up to two buttons.
* Button links are always real Django URLs. Pick a collection, a product, Shop/New/Bestsellers/Offers, the Scent Finder or Our Story. A custom path is validated with Django's URL resolver before it can be saved.
* With no slides in the database, three built-in slides are shown, so the homepage never loses its banner.

### Navigation

* **Compact header:** Menu, search, logo, account, wishlist and bag. It floats transparently over the hero, turns solid emerald once you scroll, and hides while scrolling down (the mobile bottom bar does the same), so content gets the screen.
* **Slide-out sidebar menu** (desktop and mobile):
  * Search box.
  * **Best-selling collections:** photo tiles ranked by units sold, falling back to the number of bestsellers.
  * Large serif links.
  * Sliding sub-panels for *Collections*, *Scent families* and *Shop by*.
  * A "Bestseller of the moment" spotlight.
  * Account shortcuts and the language switcher.
  * Staggered animations, swipe to close on touch, Esc to close.
* The menu data is cached and refreshed automatically whenever products or collections change (`catalog/navigation.py`).
* A test crawls every internal link on the main pages to guarantee no broken URLs.

### Imagery

Every photograph in the demo (hero banners, products with a hover detail shot, collections, scent families, editorial) is a photorealistic 3D render produced by the scripts in `tools/renders/` (Blender Cycles). `seed_store` attaches them to products, collections and hero slides. Replace any of them with real photography in the admin.

### Fragrance notes: pyramid, accords and icons (all editable in the admin)

The admin is under **Catalogue**:

| Admin section | What you edit |
|---|---|
| **Note families** | Citrus, Floral, Woody, Spicy, Amber, Musky, Gourmand, Green, Aquatic, Fruity, Earthy, Leather, Powdery, Aromatic. Each has a colour (colour picker), an illustrated icon (visual picker) and a "what it smells like" line. They drive the *Main accords* bars. |
| **Notes** | About 60 ingredients, such as Bergamot, Taif Rose, Cambodian Oud and Saffron. Each has a family, a **real ingredient photo** (44 built-in photographs, one per icon, or upload your own), an illustrated icon (44 built-in, or upload an SVG/PNG), an optional colour and a customer-friendly description shown in the tooltip. |
| **Product → Fragrance pyramid** | An inline where each row is a note, a layer (Top / Heart / Base), an intensity from 1 to 5, and an order. The form shows a live *"What customers see"* preview. |
| **Product → Best seasons / Occasions** | Checkboxes, shown to customers as illustrated chips. |

What customers get, with no plain-text note lists anywhere:
* **Product page "scent story":**
  * A pyramid of three tiers with illustrated note cards, a strength meter and a tap/hover tooltip explaining each note.
  * **Main accords** bars, calculated as intensity × layer weight per family.
  * A **scent journey** graph showing when the top, heart and base notes appear over the hours.
  * Character meters, plus season, occasion and wearer chips.
* **Product cards:** overlapping note icons. **Quick view:** notes by layer plus an accord colour strip. **Search suggestions:** note icons.
* **Shop filters:** *Notes* (illustrated chips; "Oud" also matches Cambodian/Hindi Oud) and *Season*.

The icons are SVGs in `static/img/notes/`, generated by `python tools/note_icons.py` (add your own there).

### Combo offers (admin: **Combo offers**)

* A combo is a bundle of specific sizes, such as *Royal Oud 6 ml + Oud Al Layl 6 ml*, priced as a **percentage off**, a **fixed bundle price** or an **amount off**. It can have optional start and end dates and a homepage toggle. The admin shows the regular price, the combo price and the saving.
* Combos appear on the homepage ("Better together"), on every product page that belongs to a combo (lazy-loaded, with "This fragrance" marked) and on `/offers/`. They're also linked in the menu and footer.
* **Add combo to bag** adds all the items in one click. The saving is applied **automatically** whenever the bag holds a complete combo, however the items were added. If several combos match, the best savings come first and each bottle counts towards only one combo.
* The bag and cart show a "Combo savings" line (with the combo name), and the cart page suggests *"Complete The Oud Duo and save ₹627"*. The discount and the combo name are saved on the order and shown in the confirmation email.

### Sizes everywhere
* Product cards (shop, homepage, wishlist, related, recently viewed) have **size pills**. Choosing one updates the price and what "Add" puts in the bag.
* In the bag drawer and on the cart page each line has a **size selector**. It swaps the size, merging quantities within stock.
* On the product page the chosen size is kept in the URL (`?size=12-ml`).

### Related products
"You may also love" ranks fragrances by **shared notes** first, then collection, and shows why ("✦ Shares Oud, Amber"). It appears on product pages (lazy), the cart page, the wishlist and the order-confirmation page.

### Addresses, contact & sharing
* Address and checkout forms list **every Indian state and union territory** in a grouped dropdown. Typing a 6-digit **PIN code pre-selects the state** automatically (India Post prefix map in `core/india.py`), and PINs are validated.
* The contact page has spacious, fully clickable cards for email, phone, WhatsApp (if `WHATSAPP_NUMBER` is set) and order tracking.
* **Email links everywhere** open a chooser on desktop: mail app, Gmail, Outlook, Yahoo Mail or copy address. This works even without a desktop mail client. Phones open their mail app directly.
* Product pages have a **Share** button: the native share sheet on phones, or WhatsApp, email and copy link elsewhere.

### Performance: lean queries, GET parameters and AJAX

* Listings use correlated subqueries for price, stock and rating, plus three targeted prefetches: images only, active variants, and notes with their family. Long text fields are deferred.
* Shop facets for scent, wearer, concentration, season **and the price range** come from **one grouped query**, plus one query for popular notes. They run only on full page loads. AJAX result swaps cost just *count + page + 3 prefetches*.
* The Scent Finder ranks products **inside the database** (one `CASE WHEN` scoring query), not in Python.
* Everything is driven by GET parameters, so URLs are shareable and the back button works: `?scent=&note=&season=&price_min=&sort=&page=` on the shop, `?size=6-ml` on products, `?sort=top&page=2` on reviews, `?kind=new` for homepage tabs.
* Loaded on demand via AJAX:
  * the bag drawer, when opened;
  * homepage "New arrivals" / "Editor's picks" tabs, on click (prefetched on hover);
  * related products, when scrolled near;
  * "Load more" reviews and review sorting;
  * quick view, search suggestions, recently viewed and Scent Finder results.
* Cached and invalidated automatically by signals: the menu's best-selling collections and spotlight, the hero slides, and the homepage collections. The nav categories are a lazy list, queried at most once and only if rendered.
* Added indexes for the listing subqueries: variants `(product, is_active, price)`, reviews `(product, is_approved, -created_at)` and notes `(note, product)`.
* `catalog.tests.QueryBudgetTests` fails the build if a page exceeds its query budget. It also proves the query count **does not grow with the catalogue size** (no N+1) and that ordinary pages never load the bag.

### Interactive features (progressive enhancement, so every link and form still works without JS)

* Smart sticky header (transparent over the hero, hides on scroll down), slide-out menu with sub-panels, rotating announcement bar
* Mobile: slide-in menu, app-style **bottom navigation** (auto-hides on scroll), filter drawer, sticky "Add to bag" bar, swipeable carousels, bottom-sheet quick view; safe-area (notch) aware
* **Live search** overlay (press `/` anywhere) with keyboard navigation and highlighted matches
* **AJAX cart drawer**: add, update and remove without page reloads, plus a free-shipping progress bar
* **Wishlist hearts** with animation (works for guests and syncs after login)
* **Quick view** modal with size selector
* **Shop filters** update results instantly (scent family, wearer, concentration, dual price slider, toggles, sort). URLs stay shareable and the back button works.
* Product page: image zoom, size pills with live price and stock urgency (selected size kept in the URL), delivery-date estimate, illustrated scent story, review summary with sortable/"load more" reviews and star-rating input, lazy related products and **recently viewed**
* **Scent Finder** quiz, a four-step personal recommendation engine
* Scroll-reveal animations, count-up stats, golden-dust particle hero, parallax, confetti on order confirmation
* **Menu wishlist**: "Wishlist" in the slide-out menu opens a sub-panel (fetched on demand) where items can be added to the bag or removed *without leaving the menu*
* **Notifications & feedback**: toasts with titles, merged duplicates (×2), longer display for errors and placement above open drawers; a sticky warning when the connection drops; a styled confirmation dialog for destructive actions (`data-confirm`, `data-confirm-title`, `data-confirm-ok`, `data-confirm-danger`)
* **Inline form validation** on every form: friendly messages under each field (required, email, PIN, phone, matching passwords), live re-checks while typing, and the first problem is scrolled into view and focused — also after a server round-trip
* Accessible: native `<dialog>` focus trapping, Esc to close, skip link, ARIA states, `prefers-reduced-motion` respected
* Multilingual: English, Arabic, Hindi and Urdu, with full **RTL** layout for Arabic and Urdu

JavaScript behaviours are attached through `data-*` attributes, e.g. `data-cart-form`, `data-wishlist-form`, `data-quick-view="<url>"`, `data-overlay-open="cart-drawer"`, `data-toggle="#id"`, `data-copy="text"`, `data-tabs`, `data-carousel` and `data-count-to="40"`.

---

## 4. Managing the store (admin)

* **Categories:** name, tagline, image, ordering.
* **Products:** fragrance profile (family, wearer, longevity, projection, seasons, occasions), the **fragrance pyramid** (notes with layer and intensity, with a live preview) and visibility flags. Variants (size, price, compare-at price, stock) and media (images, video, primary image) are edited inline.
* **Notes & note families:** illustrated icons, colours and descriptions (see above).
* Products without photos automatically show an **illustrated bottle** in their scent-family colours. Upload images to replace it. The first image is the main photo and the second is shown on hover.
* **Hero slides:** manage the homepage banner, including images, text, buttons, order and visibility.
* **Orders:** update status and payment status directly from the list. Customers see the change in their tracking timeline.
* **Reviews** (approve/hide, with customer photo/video previews), **customers & addresses** (incl. email-verified status), **notifications**, **newsletter subscribers**, **contact messages**.

---

## 5. Configuration

Settings come from environment variables (see `.env.example`):

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | Core Django |
| `DB_ENGINE=postgres`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | PostgreSQL (install `psycopg[binary]`) |
| `STORE_NAME`, `FREE_SHIPPING_THRESHOLD`, `SHIPPING_FLAT_RATE`, `SUPPORT_EMAIL`, `SUPPORT_PHONE`, `INSTAGRAM_URL`, `FACEBOOK_URL`, `WHATSAPP_NUMBER` | Store |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | Outgoing e-mail |
| `SITE_URL` | Absolute links in e-mails sent outside a request (order status updates) |
| `REVIEW_REQUIRES_DELIVERY` | `True` = customers can review only after delivery |
| `SECURE_HSTS_SECONDS`, `BEHIND_PROXY`, `SECURE_SSL_REDIRECT` | Production hardening |

### Production

```bash
export DJANGO_SETTINGS_MODULE=config.settings.production
export SECRET_KEY='a-long-random-string'  ALLOWED_HOSTS='yourdomain.com'
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy
gunicorn config.wsgi        # wsgi/asgi default to production settings
```

Review uploads can reach ~80 MB per request: allow it at the proxy (e.g. nginx `client_max_body_size 80m;`) and serve `MEDIA_ROOT` (or use object storage).

### Translations

UI strings use `{% translate %}` / `gettext`. To add translations:

```bash
python manage.py makemessages -l ar -l hi -l ur
# edit locale/<lang>/LC_MESSAGES/django.po, then
python manage.py compilemessages
```

---
