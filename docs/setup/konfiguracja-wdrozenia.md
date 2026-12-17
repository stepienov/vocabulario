# Konfiguracja wdrożenia backendu

Jedyna pełna lista zmiennych środowiska dla wdrożenia (`staging`, `beta`, `production`). Wartości ustawia się w Railway, nigdy w repozytorium. Wszystkie ustawienia razem z lokalnymi i ich wartości domyślne opisuje [`.env.example`](../../.env.example).

Zmiana konfiguracji na Railway wymaga osobnego zlecenia ([zasady operacji](./railway-cli.md#zmiany-produkcji)).

## Adresy

| Adres | Rola |
|---|---|
| `https://vocabulario.io` | Produkcja: strony publiczne i API (`/api/v1`). Tego adresu używamy w dokumentach, buildach i testach po wdrożeniu |
| Domyślny adres `*.up.railway.app` | Techniczny adres Railway; nie podajemy go w instrukcjach ani w aplikacji |

## Sprawdzenie po wdrożeniu

- `GET /health` potwierdza tylko, że proces działa.
- `GET /health/ready` sprawdza konfigurację, schemat, bazę i cykl utrzymania. Przy błędnej konfiguracji zwraca 503, a log startu wymienia nazwy z kolumny „Nazwa w logu”, bez wartości.

`DATABASE_URL` i `PORT` dostarcza Railway. Brak `ENVIRONMENT` oznacza `production`, ale ustawiamy go jawnie.

## Wymagane

Bez poprawnej wartości każdej z tych zmiennych `/health/ready` zwraca 503.

| Zmienna | Wartość | Nazwa w logu |
|---|---|---|
| `ENVIRONMENT` | `staging`, `beta` albo `production` | `environment` |
| `DATABASE_URL` | Baza poza `localhost`; w Railway referencja do usługi PostgreSQL | `database_url` |
| `JWT_SECRET` | Losowy, co najmniej 32 znaki | `jwt_secret` |
| `AUTH_REFRESH_RETRY_KEY` | Klucz Fernet, inny niż `JWT_SECRET` | `auth_refresh_retry_key` |
| `AUTH_RATE_LIMIT_KEY` | Losowy, co najmniej 32 znaki, inny niż pozostałe sekrety | `auth_rate_limit_key` |
| `MAIL_OUTBOX_KEY` | Osobny klucz Fernet | `mail_outbox_key` |
| `TRUSTED_PROXY_HOPS` | Liczba proxy przed API, co najmniej `1` | `trusted_proxy_hops` |
| `ALLOWED_ORIGINS` | Publiczne adresy `https://` po przecinku albo jawnie pusta wartość; domyślna jest lokalna i nie przejdzie | `allowed_origins` |
| `PUBLIC_APP_ORIGIN` | `https://vocabulario.io`, bez ścieżki | `public_app_origin` |
| `MAIL_TRANSPORT` | `resend` | `mail_transport` |
| `RESEND_API_KEY` | Klucz Resend | `resend_api_key` |
| `MAIL_FROM` | Adres nadawcy | `mail_from` |
| `MAIL_REPLY_TO` | Adres odpowiedzi | `mail_reply_to` |
| `GOOGLE_OAUTH_CLIENT_ID` | ID klienta typu „Aplikacja internetowa” | `google_oauth_client_id` |
| `OPENAI_API_KEY` | Klucz OpenAI | `openai_api_key` |
| `AI_MONTHLY_WARN_USD`, `AI_MONTHLY_HARD_USD` | Próg ostrzeżenia i twardy limit wydatków AI na miesiąc UTC; `0 < WARN ≤ HARD` | `ai_monthly_budget` |
| `OPERATOR_NAME` | Nazwa operatora na stronach publicznych | `operator_name` |
| `SUPPORT_EMAIL` | Monitorowany adres wsparcia | `support_email` |

Klucz Fernet: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`.

## Wymagane warunkowo

| Zmienna | Kiedy i jaka wartość | Nazwa w logu |
|---|---|---|
| `ACCOUNT_ERASURE_KEY`, `ACCOUNT_ERASURE_KEY_VERSION` | Gdy `ACCOUNT_DELETION_ENABLED=true`: klucz co najmniej 32 znaki, inny niż pozostałe sekrety, i wersja większa od 0. Klucza nie rotujemy przy zwykłym wdrożeniu | `account_erasure_key` |
| `ADMIN_COOKIE_SECRET` | Gdy panel jest włączony (`ADMIN_USERNAME` i `ADMIN_PASSWORD`): co najmniej 32 znaki, inny niż pozostałe sekrety | `admin_cookie_secret` |
| `ADMIN_SESSION_VERSION` | Gdy panel jest włączony: co najmniej `1` | `admin_session_version` |
| `APP_UPDATE_URL` | Gdy `MIN_APP_VERSION_CODE` > 0: `https://play.google.com/store/apps/details?id=<ANDROID_PACKAGE>`. Procedura: [wymuszenie aktualizacji](./wydanie-android.md#wymuszenie-aktualizacji-http-426) | `app_update` |
| `ANTHROPIC_API_KEY` | Gdy `LLM_IMPORT_PROVIDER=anthropic` | `anthropic_api_key` |
| `LLM_LOOKUP_MODEL`, `LLM_ENRICHMENT_MODEL`, `LLM_LIGHT_MODEL`, `LLM_IMPORT_LAYOUT_MODEL` | Gdy zmieniasz model: musi mieć cenę w `backend/app/services/llm_pricing.py` | `llm_model_pricing` |
| `OPERATOR_ALERT_EMAIL` | Gdy alerty mają iść gdzie indziej niż na `SUPPORT_EMAIL`: poprawny adres | `operator_alert_email` |

Tych ustawień we wdrożeniu nie zmieniamy, bo inna wartość też daje 503: `DEBUG=false` (`debug`), `LLM_MOCK=false` (`llm_mock`), `JWT_ALGORITHM=HS256` (`jwt_algorithm`), `ACCESS_TOKEN_EXPIRE_MINUTES` większe od 0 (`token_expiry`).

## Przełączniki i integracje

`/health/ready` ich nie sprawdza; brak wartości wyłącza funkcję.

| Zmienna | Działanie |
|---|---|
| `RESEND_WEBHOOK_SECRET` | Podpis webhooka Resend; bez niego endpoint webhooka zwraca 503 |
| `ANDROID_PACKAGE`, `ANDROID_CERT_SHA256` | App Links: pakiet i odciski certyfikatów SHA-256 |
| `EMAIL_VERIFICATION_GATE` | Wymaga potwierdzonego adresu do nauki |
| `LEGAL_ACCEPTANCE_ENFORCED` | Wymaga akceptacji warunków |
| `PROFILE_UPDATE_REQUIRES_REVISION` | Odrzuca zmianę profilu bez `expected_revision` |
| `ACCOUNT_DELETION_ENABLED` | Włącza usuwanie konta |
| `MIN_APP_VERSION_CODE` | Minimalna wersja Androida; `0` wyłącza bramkę |
| `LLM_STORE_PAYLOADS` | Kopie promptów i odpowiedzi; we wdrożeniu zostaje `false` |

Warunki włączenia każdego przełącznika opisują komentarze w [`.env.example`](../../.env.example).
