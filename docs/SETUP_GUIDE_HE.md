# Financial Market Data Warehouse — מדריך התקנה והרצה

המדריך הזה מסביר איך להריץ את פרויקט **Financial Market Data Warehouse** ממחשב חדש.

דרך ההרצה המומלצת משתמשת ב־Docker גם עבור ה־Python pipeline וגם עבור PostgreSQL, ולכן בהרצה רגילה אין צורך להתקין Python או PostgreSQL ישירות על המחשב.

---

## 1. דרישות מקדימות

יש להתקין:

* Git
* Docker Desktop
* Twelve Data API key
* חיבור לאינטרנט

בדיקת Git:

```bash
git --version
```

בדיקת Docker:

```bash
docker --version
```

בדיקת Docker Compose:

```bash
docker compose version
```

וודא ש־Docker Desktop פועל:

```bash
docker info
```

אם `docker info` נכשל, הפעל את Docker Desktop לפני שממשיכים.

---

## 2. הורדת הפרויקט מ־GitHub

שכפל את ה־repository:

```bash
git clone https://github.com/Harelazo/financial-market-data-warehouse.git
```

היכנס לתיקיית הפרויקט:

```bash
cd financial-market-data-warehouse
```

קבצים ותיקיות מרכזיים בפרויקט:

```text
compose.yaml
Dockerfile
requirements.txt
.env.example
src/
tests/
docs/
scripts/
```

---

## 3. יצירת קובץ Environment

צור קובץ `.env` מקומי מתוך התבנית המצורפת:

```bash
cp .env.example .env
```

פתח אותו לעריכה:

```bash
nano .env
```

הקובץ מכיל:

```env
TWELVE_DATA_API_KEY=your_twelve_data_api_key_here

POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=financial_market
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_postgres_password_here

SCHEDULED_SYMBOLS="AAPL MSFT NVDA"
SCHEDULED_START_DATE="2025-01-01"
```

### משתנים נדרשים

#### `TWELVE_DATA_API_KEY`

ה־API key שלך עבור Twelve Data.

בהרצה אמיתית של ה־pipeline נדרש API key תקין.

---

#### `POSTGRES_HOST`

עבור גישה מקומית השתמש ב:

```env
POSTGRES_HOST=localhost
```

כאשר ה־pipeline רץ בתוך Docker Compose, הערך הזה נדרס אוטומטית ל:

```text
database
```

כך ש־pipeline container יכול לתקשר עם PostgreSQL container דרך הרשת הפנימית של Docker.

---

#### `POSTGRES_PORT`

ה־host port המשמש לגישה ל־PostgreSQL:

```env
POSTGRES_PORT=5432
```

---

#### `POSTGRES_DB`

שם בסיס הנתונים:

```env
POSTGRES_DB=financial_market
```

---

#### `POSTGRES_USER`

משתמש PostgreSQL:

```env
POSTGRES_USER=postgres
```

---

#### `POSTGRES_PASSWORD`

בחר סיסמה מקומית עבור PostgreSQL.

---

### משתנים עבור Scheduling

המשתנים הבאים משמשים רק את מנגנון ה־scheduling האופציונלי ב־macOS:

```env
SCHEDULED_SYMBOLS="AAPL MSFT NVDA"
SCHEDULED_START_DATE="2025-01-01"
```

הם אינם מפעילים scheduling בפני עצמם.

אין להעלות את קובץ `.env` ל־Git.

---

## 4. הפעלת PostgreSQL

הפעל את שירות בסיס הנתונים:

```bash
docker compose up -d database
```

בדוק את מצבו:

```bash
docker compose ps
```

המתן עד שה־database מדווח כ־healthy.

אם יש צורך, בדוק את ה־logs:

```bash
docker compose logs database
```

---

## 5. הרצת Pipeline עבור Ticker אחד

בהרצה הראשונה, בנה את image של ה־pipeline והרץ ticker אחד:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

ההרצה מבצעת:

1. התחברות ל־PostgreSQL.
2. יצירת טבלאות בסיס הנתונים במידת הצורך.
3. קביעה אם נדרש full load או incremental load.
4. בקשת market data מ־Twelve Data.
5. שמירת תגובת ה־API הגולמית.
6. transformation של הנתונים.
7. validation של הרשומות.
8. טעינה ל־staging.
9. טעינה ל־dimensional warehouse.
10. עדכון pipeline state של ה־ticker.
11. שמירת pipeline run history.
12. הדפסת analytics עבור ה־ticker.

לאחר שה־image כבר נבנה, בהרצות הבאות ניתן להשתמש ב:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

---

## 6. הרצת מספר Tickers

ניתן להעביר מספר ticker symbols באותה פקודה:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

ה־tickers מעובדים בצורה sequential.

לכל ticker יש:

* pipeline state עצמאי
* pipeline run עצמאי
* failure handling עצמאי

הקלט עובר normalization באמצעות:

```text
strip().upper()
```

Ticker כפול מוסר תוך שמירת הסדר המקורי.

לדוגמה:

```bash
docker compose run --rm pipeline \
  python -m src.main aapl AAPL MSFT MSFT NVDA --start-date 2025-01-01
```

יריץ בפועל:

```text
AAPL
MSFT
NVDA
```

פעם אחת לכל ticker.

---

## 7. הבנת `--start-date`

הפרמטר `--start-date` הוא חובה:

```bash
--start-date YYYY-MM-DD
```

לדוגמה:

```bash
--start-date 2025-01-01
```

התאריך הזה משמש לחישוב ה־return שמוצג למשתמש ב־analytics.

הוא **לא** קובע מאיזה תאריך ה־pipeline מושך נתונים.

תאריכי ה־extraction נקבעים אוטומטית לפי:

* incremental loading logic
* pipeline state של כל ticker

Ticker שאין לו state קודם מתחיל מה־full-load history של הפרויקט.

Ticker שכבר נטען בעבר משתמש ב־incremental loading עם overlap של 3 ימים.

---

## 8. Full Load ו־Incremental Load

כאשר ticker עדיין לא קיים במערכת, ה־pipeline מבצע full load החל מ:

```text
2021-01-01
```

לאחר ריצה מוצלחת, התאריך האחרון שנשמר בהצלחה נשמר כ־watermark של ה־ticker.

בהרצות הבאות ה־watermark משמש לבניית incremental extraction plan.

הפרויקט משתמש בכוונה ב:

```text
overlap_days = 3
```

כלומר בהרצה incremental נמשכים מחדש גם שלושת הימים האחרונים שכבר נטענו.

המטרה היא לאפשר קליטה של תיקונים היסטוריים שמגיעים מה־data provider.

Database upserts מבטיחים שהרשומות החוזרות נשארות idempotent.

ה־pipeline watermark לעולם לא יכול לזוז אחורה.

---

## 9. שמירת Raw API Output

תגובות גולמיות מ־Twelve Data נשמרות תחת:

```text
data/raw/
```

הקבצים מסודרים לפי תאריך UTC:

```text
data/raw/YYYY/MM/DD/
```

לכל API response נשמרים:

* קובץ raw JSON
* קובץ metadata JSON מתאים

דוגמה:

```text
AAPL_1day_20260817T120000000000Z.json
AAPL_1day_20260817T120000000000Z.metadata.json
```

להצגת כל קבצי ה־raw:

```bash
find data/raw -type f
```

תיקיית `data/raw` מחוברת מה־host אל ה־pipeline container, ולכן הקבצים נשארים גם לאחר שה־pipeline container הזמני נסגר.

---

## 10. Analytics Output

לאחר הרצה מוצלחת של ticker, ה־CLI מציג analytics הכוללים:

* שינוי יומי במחיר
* return מאז `--start-date`
* 20-day moving average
* 50-day moving average
* 100-day moving average
* 150-day moving average
* 200-day moving average
* מרחק מה־all-time high
* 20-day rolling volatility

ה־analytics מחושבים מתוך הנתונים השמורים ב־PostgreSQL.

---

## 11. בדיקת PostgreSQL

פתח PostgreSQL shell אינטראקטיבי:

```bash
docker compose exec database \
  sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

הצגת טבלאות הפרויקט:

```sql
\dt market_data.*
```

### Pipeline State

```sql
SELECT *
FROM market_data.pipeline_state
ORDER BY symbol;
```

### Pipeline Run History

```sql
SELECT *
FROM market_data.pipeline_run
ORDER BY run_id DESC;
```

### Staging Data

```sql
SELECT *
FROM market_data.daily_prices
ORDER BY price_date DESC
LIMIT 20;
```

### Assets

```sql
SELECT *
FROM market_data.dim_asset
ORDER BY symbol;
```

### Exchanges

```sql
SELECT *
FROM market_data.dim_exchange;
```

### Fact Table

```sql
SELECT *
FROM market_data.fact_daily_market_price
ORDER BY date_key DESC
LIMIT 20;
```

יציאה מ־PostgreSQL:

```text
\q
```

---

## 12. הרצת כל הטסטים

ב־repository קיימים 51 automated tests.

GitHub Actions מריץ את כל ה־test suite אוטומטית עבור:

```text
push
pull_request
```

סביבת ה־CI יוצרת PostgreSQL 18 משלה ואינה פונה ל־Twelve Data API האמיתי.

### הרצת הטסטים מקומית

להרצת הטסטים מקומית נדרש Python 3.14.

צור virtual environment:

```bash
python3.14 -m venv .venv
```

הפעל אותו:

```bash
source .venv/bin/activate
```

התקן dependencies:

```bash
pip install -r requirements.txt
```

וודא ש־PostgreSQL container פעיל:

```bash
docker compose up -d database
```

הטסטים משתמשים ב־database נפרד בשם:

```text
financial_market_test_db
```

אם הוא עדיין לא קיים, צור אותו פעם אחת:

```bash
docker compose exec database \
  sh -lc 'createdb -U "$POSTGRES_USER" financial_market_test_db'
```

אם PostgreSQL מדווח שה־database כבר קיים, אין צורך לבצע פעולה נוספת.

להרצת כל הטסטים:

```bash
pytest
```

ל־output מפורט יותר:

```bash
pytest -v
```

---

## 13. GitHub Actions CI

קובץ ה־workflow נמצא ב:

```text
.github/workflows/tests.yml
```

זרימת ה־CI:

```text
push / pull request
→ GitHub Actions
→ Ubuntu runner
→ PostgreSQL 18 service
→ Python 3.14
→ install requirements.txt
→ pytest
→ PASS / FAIL
```

Docker Compose אינו משמש בתוך CI.

ה־CI משתמש ב־dummy Twelve Data API key רק כדי לעבור config validation.

ה־Twelve Data API האמיתי אינו נקרא על ידי automated tests.

---

## 14. עצירת הפרויקט

עצור את שירותי Docker Compose:

```bash
docker compose down
```

הפקודה עוצרת ומסירה את ה־containers ואת הרשת.

ה־PostgreSQL named volume נשמר, ולכן נתוני בסיס הנתונים נשארים.

גם קבצי ה־raw תחת:

```text
data/raw/
```

נשארים על המחשב.

---

## 15. הפעלת הפרויקט מחדש בעתיד

הפעל שוב את PostgreSQL:

```bash
docker compose up -d database
```

בדוק:

```bash
docker compose ps
```

לאחר מכן הרץ את ה־pipeline:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

מכיוון שה־pipeline state נשמר ב־PostgreSQL, ה־ticker ממשיך מ־incremental loading במקום להתחיל מחדש.

---

## 16. איפוס מלא של בסיס הנתונים

אם רוצים למחוק בכוונה את כל נתוני PostgreSQL המקומיים ולהתחיל מאפס:

```bash
docker compose down -v
```

לאחר מכן:

```bash
docker compose up -d database
```

הרצת ticker הבאה תתנהג כמו first run מכיוון שה־pipeline state נמחק.

שים לב:

```bash
docker compose down -v
```

מוחק את PostgreSQL volume של הפרויקט.

הוא **לא** מוחק את קבצי ה־raw שנמצאים תחת:

```text
data/raw/
```

---

## 17. Scheduling אופציונלי ב־macOS

ה־repository כולל תמיכה אופציונלית ב־scheduling באמצעות macOS `launchd`.

Scheduling אינו מופעל אוטומטית.

תמיד ניתן להריץ את ה־pipeline ידנית ללא הגדרת scheduler.

### דרישות

Scheduling דורש:

* macOS
* Docker Desktop
* קובץ `.env` תקין
* שהפרויקט כבר נבדק ידנית ועובד

Docker Desktop צריך להיות זמין בזמן שההרצה המתוזמנת מתחילה.

---

### יצירת LaunchAgent

צור את תיקיית LaunchAgents אם היא אינה קיימת:

```bash
mkdir -p ~/Library/LaunchAgents
```

העתק את ה־template:

```bash
cp scripts/com.financialmarket.pipeline.plist.example \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

מצא את הנתיב המלא של הפרויקט:

```bash
pwd
```

לדוגמה:

```text
/Users/example/projects/financial-market-data-warehouse
```

פתח את קובץ ה־LaunchAgent:

```bash
nano ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

החלף:

```text
__PROJECT_ROOT__
```

בנתיב המלא שקיבלת מ־`pwd`.

לדוגמה:

```xml
<string>/Users/example/projects/financial-market-data-warehouse/scripts/run_scheduled_pipeline.sh</string>
```

ה־template כולל גם שעה ודקה להרצה.

ניתן לשנות אותן לפי הצורך.

---

### בדיקת תקינות ה־plist

```bash
plutil -lint \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

התוצאה אמורה להיות:

```text
OK
```

---

### הפעלת Scheduling

```bash
launchctl bootstrap gui/$(id -u) \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

---

### בדיקה שה־job מותקן

```bash
launchctl print \
  gui/$(id -u)/com.financialmarket.pipeline
```

---

### הרצה מיידית

כדי לבדוק את ה־scheduler בלי להמתין לשעה המתוזמנת:

```bash
launchctl kickstart -k \
  gui/$(id -u)/com.financialmarket.pipeline
```

ה־scheduling wrapper כותב את output של ה־pipeline אל:

```text
logs/scheduled_pipeline.log
```

---

### ביטול Scheduling

```bash
launchctl bootout gui/$(id -u) \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

ביטול ה־LaunchAgent אינו מוחק את הפרויקט או את בסיס הנתונים.

---

### הפעלה מחדש בעתיד

```bash
launchctl bootstrap gui/$(id -u) \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

---

### Tickers להרצה מתוזמנת

ה־scheduler משתמש בערכים הבאים מתוך `.env`:

```env
SCHEDULED_SYMBOLS="AAPL MSFT NVDA"
SCHEDULED_START_DATE="2025-01-01"
```

לדוגמה:

```env
SCHEDULED_SYMBOLS="AAPL MSFT"
```

יגרום ל־scheduling wrapper להריץ את שני ה־tickers sequentially.

ה־wrapper משתמש גם ב־local lock כדי למנוע overlapping scheduled runs.

אם scheduled run קודם עדיין פעיל, ההרצה החדשה תעשה skip.

---

## 18. Troubleshooting

### Docker Desktop לא פועל

בדוק:

```bash
docker info
```

אם הפקודה נכשלת, הפעל את Docker Desktop.

---

### Port 5432 כבר תפוס

ברירת המחדל חושפת PostgreSQL דרך:

```text
localhost:5432
```

ב־macOS ניתן לבדוק מי משתמש ב־port:

```bash
lsof -i :5432
```

בדוק גם containers פעילים:

```bash
docker ps
```

אם עותק אחר של הפרויקט פעיל, עצור אותו מתוך התיקייה שלו:

```bash
docker compose down
```

עבור לתיקיית הפרויקט הרצויה והפעל:

```bash
docker compose up -d database
```

אפשרות אחרת היא לשנות ב־`.env`:

```env
POSTGRES_PORT=5432
```

ל־port פנוי, לדוגמה:

```env
POSTGRES_PORT=5433
```

בתוך Docker, PostgreSQL עדיין משתמש ב־port הפנימי `5432`.

---

### Database אינו Healthy

בדוק:

```bash
docker compose ps
```

לאחר מכן:

```bash
docker compose logs database
```

אם צריך, הפעל מחדש:

```bash
docker compose down
docker compose up -d database
```

---

### Twelve Data API Key לא תקין

בדוק את:

```env
TWELVE_DATA_API_KEY=...
```

בתוך `.env`.

וודא שה־placeholder מ־`.env.example` הוחלף ב־API key אמיתי.

---

### Pipeline Image ישן

בנה מחדש:

```bash
docker compose build pipeline
```

ואז הרץ:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

או בנה והרץ בפקודה אחת:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

---

### בדיקת Database Logs

```bash
docker compose logs database
```

---

### בדיקת Scheduled Pipeline Logs

```bash
cat logs/scheduled_pipeline.log
```

---

## 19. תיעוד Architecture

להסבר מפורט יותר על architecture והחלטות התכנון של הפרויקט:

```text
docs/PROJECT_WALKTHROUGH.md
```

למדריך מסודר להצגת הפרויקט בראיון טכני:

```text
docs/DEMO_GUIDE.md
```

Architecture diagram:

```text
docs/diagrams/architecture.png
```

Warehouse schema diagram:

```text
docs/diagrams/warehouse-schema.png
```

---

## 20. סדר הרצה מלא ממחשב חדש

ה־flow הבסיסי המלא:

```text
clone repository
→ כניסה לתיקיית הפרויקט
→ יצירת .env מתוך .env.example
→ הכנסת Twelve Data API key
→ הגדרת PostgreSQL password
→ הפעלת Docker Desktop
→ הפעלת PostgreSQL
→ בניית pipeline image
→ הרצת ticker
→ בדיקת raw output ו-PostgreSQL
→ הרצת tickers נוספים
→ עצירת הפרויקט בסיום
```

רצף הפקודות המינימלי:

```bash
git clone https://github.com/Harelazo/financial-market-data-warehouse.git
cd financial-market-data-warehouse

cp .env.example .env

docker compose up -d database

docker compose run --rm --build pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

לאחר עריכת `.env` עם Twelve Data API key אמיתי ו־PostgreSQL password, הפרויקט מוכן להרצה רגילה.
