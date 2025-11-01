import datetime
from collections import defaultdict

from dateutil import tz
from flask import Flask, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///beekeeping.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Yard(db.Model):
    __tablename__ = "yards"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    address = db.Column(db.String(200))
    note = db.Column(db.String(300))
    hives = db.relationship("Hive", backref="yard", lazy=True)


class Hive(db.Model):
    __tablename__ = "hives"
    id = db.Column(db.Integer, primary_key=True)
    yard_id = db.Column(db.Integer, db.ForeignKey("yards.id"), nullable=False)
    identifier = db.Column(db.String(50), nullable=False)
    lineage = db.Column(db.String(120))
    queen_year = db.Column(db.Integer)
    strength_rank = db.Column(db.String(20))
    status = db.Column(db.String(200))
    inspections = db.relationship("Inspection", backref="hive", lazy=True)
    tasks = db.relationship("Task", backref="hive", lazy=True)
    feedings = db.relationship("Feeding", backref="hive", lazy=True)


class Inspection(db.Model):
    __tablename__ = "inspections"
    id = db.Column(db.Integer, primary_key=True)
    inspected_on = db.Column(db.Date, nullable=False)
    hive_id = db.Column(db.Integer, db.ForeignKey("hives.id"), nullable=False)
    colony_strength = db.Column(db.String(50))
    queen_status = db.Column(db.String(100))
    brood_area = db.Column(db.Integer)
    honey_stores = db.Column(db.Integer)
    queen_cells = db.Column(db.Integer)
    mite_method = db.Column(db.String(50))
    mite_count = db.Column(db.Integer)
    symptoms = db.Column(db.String(500))
    photo_url = db.Column(db.String(400))
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)


class Task(db.Model):
    __tablename__ = "tasks"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    hive_id = db.Column(db.Integer, db.ForeignKey("hives.id"))
    yard_id = db.Column(db.Integer, db.ForeignKey("yards.id"))
    due_date = db.Column(db.Date, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(50), default="未着手")
    notifications_enabled = db.Column(db.Boolean, default=True)
    yard = db.relationship("Yard", backref=db.backref("tasks", lazy=True))


class Feeding(db.Model):
    __tablename__ = "feedings"
    id = db.Column(db.Integer, primary_key=True)
    fed_on = db.Column(db.Date, nullable=False)
    hive_id = db.Column(db.Integer, db.ForeignKey("hives.id"), nullable=False)
    concentration = db.Column(db.Integer)
    amount_ml = db.Column(db.Integer)
    purpose = db.Column(db.String(100))
    note = db.Column(db.String(300))


class Stock(db.Model):
    __tablename__ = "stocks"
    id = db.Column(db.Integer, primary_key=True)
    item = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit = db.Column(db.String(50), nullable=False)
    minimum = db.Column(db.Integer, nullable=False)


class DiseaseStatus(db.Model):
    __tablename__ = "diseases"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    checklist = db.Column(db.String(400))
    notes = db.Column(db.String(400))
    completed = db.Column(db.Boolean, default=False)
    updated_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)


class Setting(db.Model):
    __tablename__ = "settings"
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.String(400))


SEASON_TASKS = {
    "春": ["継箱準備", "分蜂対策", "女王更新検討"],
    "夏": ["ダニ検査", "蜜蓋切り", "採蜜計画"],
    "秋": ["給餌強化", "越冬準備", "巣門調整"],
    "冬": ["保温確認", "貯蜜チェック", "女王状態確認"],
}


def initialize_database():
    db.create_all()

    if not Yard.query.first():
        yard1 = Yard(name="山の蜂場", address="長野県松本市", note="標高900m")
        yard2 = Yard(name="里の蜂場", address="長野県安曇野市", note="果樹園そば")
        db.session.add_all([yard1, yard2])
        db.session.commit()

    if not Hive.query.first():
        hive1 = Hive(yard_id=1, identifier="A-1", lineage="イタリアン", queen_year=2022, strength_rank="強", status="健全")
        hive2 = Hive(yard_id=1, identifier="A-2", lineage="バッキファスト", queen_year=2021, strength_rank="中", status="蜂数多め")
        hive3 = Hive(yard_id=2, identifier="B-1", lineage="在来交雑", queen_year=2023, strength_rank="強", status="継箱検討")
        db.session.add_all([hive1, hive2, hive3])
        db.session.commit()

    if not Inspection.query.first():
        inspection1 = Inspection(
            inspected_on=datetime.date.today() - datetime.timedelta(days=5),
            hive_id=1,
            colony_strength="強勢",
            queen_status="産卵良好",
            brood_area=7,
            honey_stores=5,
            queen_cells=4,
            mite_method="粉砂糖",
            mite_count=9,
            symptoms="異常なし",
            photo_url="https://example.com/photo1.jpg",
        )
        inspection2 = Inspection(
            inspected_on=datetime.date.today() - datetime.timedelta(days=12),
            hive_id=2,
            colony_strength="中勢",
            queen_status="女王確認",
            brood_area=5,
            honey_stores=6,
            queen_cells=2,
            mite_method="落下板",
            mite_count=4,
            symptoms="巣箱底に粉砂糖",
            photo_url="https://example.com/photo2.jpg",
        )
        db.session.add_all([inspection1, inspection2])
        db.session.commit()

    if not Task.query.first():
        today = datetime.date.today()
        spring_task = Task(
            title="継箱設置準備",
            hive_id=1,
            yard_id=1,
            due_date=today + datetime.timedelta(days=3),
            category="継箱",
            status="未着手",
        )
        mite_task = Task(
            title="粉砂糖法でのダニ再検",
            hive_id=2,
            yard_id=1,
            due_date=today + datetime.timedelta(days=7),
            category="ダニ処理",
            status="予定",
        )
        feeding_task = Task(
            title="夜間給餌 1:1",
            hive_id=3,
            yard_id=2,
            due_date=today + datetime.timedelta(days=1),
            category="給餌",
            status="進行中",
        )
        db.session.add_all([spring_task, mite_task, feeding_task])
        db.session.commit()

    if not Feeding.query.first():
        feed1 = Feeding(
            fed_on=datetime.date.today() - datetime.timedelta(days=2),
            hive_id=3,
            concentration=60,
            amount_ml=1200,
            purpose="越冬",
            note="夜間実施",
        )
        feed2 = Feeding(
            fed_on=datetime.date.today() - datetime.timedelta(days=10),
            hive_id=1,
            concentration=50,
            amount_ml=800,
            purpose="刺激",
            note="花粉不足",
        )
        db.session.add_all([feed1, feed2])
        db.session.commit()

    if not Stock.query.first():
        sugar = Stock(item="上白糖", quantity=25, unit="kg", minimum=15)
        pollen = Stock(item="花粉代用飼料", quantity=8, unit="kg", minimum=5)
        jar = Stock(item="給餌瓶", quantity=12, unit="本", minimum=10)
        db.session.add_all([sugar, pollen, jar])
        db.session.commit()

    if not DiseaseStatus.query.first():
        diseases = [
            ("バロアダニ", "粉砂糖法/落下板のチェック, 羽化不良確認, 翅の変形確認"),
            ("アカリンダニ", "呼吸困難蜂の確認, 巣箱前の死蜂確認"),
            ("ノゼマ病", "下痢跡チェック, 貯蜜枠の異臭確認"),
            ("チョーク病", "ミイラ化幼虫確認, 巣門前の白い粒確認"),
        ]
        for name, checklist in diseases:
            db.session.add(DiseaseStatus(name=name, checklist=checklist, notes="", completed=False))
        db.session.commit()

    if not Setting.query.filter_by(key="weather_region").first():
        db.session.add(Setting(key="weather_region", value="松本市"))
        db.session.add(Setting(key="weather_condition", value="晴れ時々曇り 最高18℃/最低8℃"))
        db.session.commit()


def get_setting(key: str, default: str = "") -> str:
    record = Setting.query.filter_by(key=key).first()
    return record.value if record else default


def set_setting(key: str, value: str) -> None:
    record = Setting.query.filter_by(key=key).first()
    if record:
        record.value = value
    else:
        record = Setting(key=key, value=value)
        db.session.add(record)
    db.session.commit()


def calculate_swarm_risk() -> str:
    latest_by_hive: dict[int, Inspection] = {}
    for inspection in Inspection.query.order_by(Inspection.inspected_on.desc()).all():
        if inspection.hive_id not in latest_by_hive:
            latest_by_hive[inspection.hive_id] = inspection

    risk_score = 0
    today = datetime.date.today()
    for inspection in latest_by_hive.values():
        days_since = (today - inspection.inspected_on).days
        if days_since > 30:
            continue

        if inspection.queen_cells and inspection.queen_cells >= 5:
            risk_score += 3
        elif inspection.queen_cells and inspection.queen_cells >= 2:
            risk_score += 2
        if inspection.colony_strength in {"強勢", "非常に強い"}:
            risk_score += 2
        if inspection.brood_area and inspection.brood_area >= 7:
            risk_score += 2
        elif inspection.brood_area and inspection.brood_area >= 5:
            risk_score += 1

    if risk_score >= 6:
        return "高"
    if risk_score >= 3:
        return "中"
    return "低"


def calculate_mite_alert():
    latest = Inspection.query.filter(Inspection.mite_count.isnot(None)).order_by(
        Inspection.inspected_on.desc()
    ).first()
    if not latest:
        return "未検査", None

    days_since = (datetime.date.today() - latest.inspected_on).days
    per_100 = None
    if latest.mite_method == "粉砂糖":
        per_100 = round(latest.mite_count / 3, 1)
    elif latest.mite_method == "落下板":
        per_100 = latest.mite_count

    if per_100 is not None and per_100 >= 3:
        status = "ダニ対策要"
    elif days_since > 14:
        status = "再検査時期"
    else:
        status = "良好"
    return status, per_100


def calculate_feeding_comment():
    latest = Inspection.query.order_by(Inspection.inspected_on.desc()).first()
    if not latest:
        return "最新の内検データが必要です"

    weather = get_setting("weather_condition", "")
    comment = []
    if latest.honey_stores is not None and latest.honey_stores <= 4:
        comment.append("貯蜜が少ないため給餌を検討してください。")
    if latest.brood_area and latest.brood_area >= 6:
        comment.append("育児圏が広がっているため刺激給餌を併用すると効果的です。")

    if "最低" in weather:
        try:
            temp_part = weather.split("最低")[-1]
            low_temp = "".join(ch for ch in temp_part if ch.isdigit())
            if low_temp:
                low = int(low_temp)
                if low < 5:
                    comment.append("最低気温が低いため高濃度(60%以上)での給餌を推奨します。")
        except ValueError:
            pass

    if not comment:
        return "現在のデータでは給餌は様子見で問題ありません。"
    return "\n".join(comment)


def group_tasks_by_month(tasks):
    grouped = defaultdict(list)
    for task in tasks:
        month_key = task.due_date.strftime("%Y年%m月")
        grouped[month_key].append(task)
    return dict(sorted(grouped.items()))


def detect_season(due_date: datetime.date) -> str:
    month = due_date.month
    if month in {3, 4, 5}:
        return "春"
    if month in {6, 7, 8}:
        return "夏"
    if month in {9, 10, 11}:
        return "秋"
    return "冬"


@app.route("/", methods=["GET", "POST"])
def dashboard():
    if request.method == "POST":
        region = request.form.get("region")
        weather_text = request.form.get("weather")
        if region:
            set_setting("weather_region", region)
        if weather_text:
            set_setting("weather_condition", weather_text)
        return redirect(url_for("dashboard"))

    today = datetime.date.today()
    today_tasks = Task.query.filter(Task.due_date <= today, Task.status != "完了").order_by(
        Task.due_date
    ).all()
    swarm_risk = calculate_swarm_risk()
    mite_status, mite_per_100 = calculate_mite_alert()
    feeding_comment = calculate_feeding_comment()
    stocks = Stock.query.all()
    sugar_stock = next((s for s in stocks if "糖" in s.item), None)
    weather_region = get_setting("weather_region", "")
    weather_condition = get_setting("weather_condition", "")

    return render_template(
        "dashboard.html",
        today_tasks=today_tasks,
        weather_region=weather_region,
        weather_condition=weather_condition,
        swarm_risk=swarm_risk,
        mite_status=mite_status,
        mite_per_100=mite_per_100,
        feeding_comment=feeding_comment,
        stocks=stocks,
        sugar_stock=sugar_stock,
        today=today,
    )


@app.route("/inspections", methods=["GET", "POST"])
def inspections():
    if request.method == "POST":
        inspected_on = request.form.get("inspected_on")
        hive_id = request.form.get("hive_id")
        colony_strength = request.form.get("colony_strength")
        queen_status = request.form.get("queen_status")
        brood_area = request.form.get("brood_area")
        honey_stores = request.form.get("honey_stores")
        queen_cells = request.form.get("queen_cells")
        mite_method = request.form.get("mite_method")
        mite_count = request.form.get("mite_count")
        symptoms = request.form.get("symptoms")
        photo_url = request.form.get("photo_url")

        inspection = Inspection(
            inspected_on=datetime.datetime.strptime(inspected_on, "%Y-%m-%d").date(),
            hive_id=int(hive_id),
            colony_strength=colony_strength,
            queen_status=queen_status,
            brood_area=int(brood_area) if brood_area else None,
            honey_stores=int(honey_stores) if honey_stores else None,
            queen_cells=int(queen_cells) if queen_cells else None,
            mite_method=mite_method,
            mite_count=int(mite_count) if mite_count else None,
            symptoms=symptoms,
            photo_url=photo_url,
        )
        db.session.add(inspection)
        db.session.commit()
        return redirect(url_for("inspections"))

    inspections = Inspection.query.order_by(Inspection.inspected_on.desc()).all()
    hives = Hive.query.all()
    yards = Yard.query.all()
    return render_template("inspections.html", inspections=inspections, hives=hives, yards=yards)


@app.route("/calendar", methods=["GET", "POST"])
def calendar():
    if request.method == "POST":
        title = request.form.get("title")
        hive_id = request.form.get("hive_id") or None
        yard_id = request.form.get("yard_id") or None
        due_date = request.form.get("due_date")
        category = request.form.get("category")
        notifications_enabled = request.form.get("notifications_enabled") == "on"
        task = Task(
            title=title,
            hive_id=int(hive_id) if hive_id else None,
            yard_id=int(yard_id) if yard_id else None,
            due_date=datetime.datetime.strptime(due_date, "%Y-%m-%d").date(),
            category=category,
            notifications_enabled=notifications_enabled,
            status="未着手",
        )
        db.session.add(task)
        db.session.commit()
        return redirect(url_for("calendar"))

    tasks = Task.query.order_by(Task.due_date).all()
    grouped_tasks = group_tasks_by_month(tasks)
    hives = Hive.query.all()
    yards = Yard.query.all()
    return render_template(
        "calendar.html",
        grouped_tasks=grouped_tasks,
        hives=hives,
        yards=yards,
        detect_season=detect_season,
        SEASON_TASKS=SEASON_TASKS,
    )


@app.route("/tasks/<int:task_id>/status", methods=["POST"])
def update_task_status(task_id):
    task = Task.query.get_or_404(task_id)
    task.status = request.form.get("status", task.status)
    task.notifications_enabled = request.form.get("notifications_enabled") == "on"
    db.session.commit()
    return redirect(url_for("calendar"))


@app.route("/diseases", methods=["GET", "POST"])
def diseases():
    if request.method == "POST":
        for disease in DiseaseStatus.query.all():
            completed = request.form.get(f"completed_{disease.id}") == "on"
            notes = request.form.get(f"notes_{disease.id}")
            disease.completed = completed
            disease.notes = notes
            disease.updated_at = datetime.datetime.utcnow()
        db.session.commit()
        return redirect(url_for("diseases"))

    disease_list = DiseaseStatus.query.order_by(DiseaseStatus.name).all()
    return render_template("diseases.html", diseases=disease_list)


@app.route("/feeding", methods=["GET", "POST"])
def feeding():
    if request.method == "POST":
        if request.form.get("form_type") == "feeding":
            feeding = Feeding(
                fed_on=datetime.datetime.strptime(request.form.get("fed_on"), "%Y-%m-%d").date(),
                hive_id=int(request.form.get("hive_id")),
                concentration=int(request.form.get("concentration")) if request.form.get("concentration") else None,
                amount_ml=int(request.form.get("amount_ml")) if request.form.get("amount_ml") else None,
                purpose=request.form.get("purpose"),
                note=request.form.get("note"),
            )
            db.session.add(feeding)
            db.session.commit()
        elif request.form.get("form_type") == "stock":
            stock_id = request.form.get("stock_id")
            quantity = request.form.get("quantity")
            if stock_id:
                stock = Stock.query.get(int(stock_id))
                stock.quantity = int(quantity)
                db.session.commit()
        return redirect(url_for("feeding"))

    feedings = Feeding.query.order_by(Feeding.fed_on.desc()).all()
    stocks = Stock.query.all()
    hives = Hive.query.all()
    return render_template("feeding.html", feedings=feedings, stocks=stocks, hives=hives)


@app.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        if request.form.get("form_type") == "yard":
            yard = Yard(name=request.form.get("name"), address=request.form.get("address"), note=request.form.get("note"))
            db.session.add(yard)
            db.session.commit()
        elif request.form.get("form_type") == "hive":
            hive = Hive(
                yard_id=int(request.form.get("yard_id")),
                identifier=request.form.get("identifier"),
                lineage=request.form.get("lineage"),
                queen_year=int(request.form.get("queen_year")) if request.form.get("queen_year") else None,
                strength_rank=request.form.get("strength_rank"),
                status=request.form.get("status"),
            )
            db.session.add(hive)
            db.session.commit()
        return redirect(url_for("settings"))

    yards = Yard.query.all()
    hives = Hive.query.order_by(Hive.yard_id).all()
    return render_template("settings.html", yards=yards, hives=hives)


@app.context_processor
def inject_now():
    return {"now": datetime.datetime.now(tz=tz.gettz("Asia/Tokyo"))}


@app.before_first_request
def ensure_database():
    initialize_database()


with app.app_context():
    initialize_database()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
