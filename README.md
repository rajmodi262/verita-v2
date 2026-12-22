# Verita v2

**Evidence you can prove.**

![Verita: an engraved coin with the words Follow the money](docs/readme/hero.webp)

Every morning a bank analyst opens thousands of alerts about possible money laundering. Most are false. Verita puts the important ones first, explains each in plain words and drafts a report that is signed.

[Live demo](https://verita-v2-web.onrender.com). Choose "Try the demo as analyst". The free server sleeps, so the first load can take a minute.

## What is new

- **Detect.** It sees the shape of the money: split, scattered and gathered again.
- **Decide.** It fills the team's working hours with the alerts that matter most.
- **Defend.** Each report is checked against its evidence and signed. A changed report is noticed.

![An alert with its reasons and a map of the money](docs/readme/alert.jpg)

## Result

On 5.08 million synthetic payments from IBM, Verita reached an F1 score of 50.3%. Fixed rules reached 7.3%. F1 rewards finding laundering without raising false alarms. The best published model on the same data is still better.

## Run it

```bash
git clone https://github.com/rajmodi262/verita-v2.git
cd verita-v2
docker compose -f deploy/docker-compose.yml up --build -d
docker compose -f deploy/docker-compose.yml run --rm api verita users seed-demo
```

On Windows, open `Start Verita.bat`.

## Data model

The main tables. A signed case can always be traced back to its evidence.

```mermaid
erDiagram
  users ||--o{ model_versions : has
  model_versions ||--o{ alerts : has
  alerts ||--o{ alert_reasons : has
  alerts ||--o{ dispositions : has
  users ||--o{ dispositions : has
  users ||--o{ cases : has
  alerts ||--o{ case_alerts : has
  cases ||--o{ case_alerts : has
  cases ||--o{ case_evidence : has
  cases ||--o{ narratives : has
  users ||--o{ narratives : has
  cases ||--o{ verifications : has
  narratives ||--o{ verifications : has
  cases ||--o{ case_events : has
  users ||--o{ case_events : has
  cases ||--o{ signatures : has
  users ||--o{ signatures : has
  users {
    integer id
    string username
    string role
    integer failed_logins
    utcdatetime locked_until
  }
  model_versions {
    integer id
    string name
    string dataset
    string git_revision
    string champion_sha256
  }
  alerts {
    integer id
    int model_version_id
    string account_id
    date alert_date
    float score
  }
  alert_reasons {
    integer id
    int alert_id
    integer rank
    string feature
    float value
  }
  dispositions {
    integer id
    int alert_id
    int user_id
    string action
    string reason_code
  }
  cases {
    integer id
    string title
    string state
    int created_by
    integer current_narrative_id
  }
  case_alerts {
    int case_id
    int alert_id
  }
  case_evidence {
    int case_id
    string evidence_id
    string kind
    json payload
    string leaf_hash
  }
  narratives {
    integer id
    int case_id
    integer version
    string mode
    string provider
  }
  verifications {
    integer id
    int case_id
    int narrative_id
    boolean passed
    json report
  }
  case_events {
    integer id
    int case_id
    integer seq
    string type
    int actor_id
  }
  signatures {
    int case_id
    string merkle_root
    string key_id
    string signature
    int signed_by
  }
```

## Limits

- **Synthetic data only.** It shows that the method works, not how it does on a real bank's customers.
- The checker tests facts, not reasoning. A person approves every case.
- The signing key is stored on disk. A bank would need a hardware key store.

Videos, all results and the design are in the [full description](docs/FULL_README.md). Licence: [MIT](LICENSE)
