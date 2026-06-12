from flask import Flask, render_template, request, redirect, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO, emit
# socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")
import os

from models.freshness import predict_freshness
# from models.freshness import predict_freshness
from models.volunteer_assignment import assign_volunteer
# from models.volunteer_assignment import assign_volunteer


app = Flask(__name__)

# ---------------- CONFIG ----------------
app.config['SECRET_KEY'] = 'your-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config["DEBUG"] = True
app.config["PROPAGATE_EXCEPTIONS"] = True

# ---------------- EXTENSIONS ----------------
db = SQLAlchemy(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

# ---------------- GLOBAL ----------------
volunteer_locations = {}

# -------------------------
# User Table
# -------------------------

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))

    role = db.Column(db.String(50))

class Donation(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    food_name = db.Column(db.String(100))

    quantity = db.Column(db.Integer)

    donor_name = db.Column(db.String(100))
    
    donor_phone = db.Column(db.String(20))

    donor_location = db.Column(db.String(200))

    image = db.Column(db.String(200))

    donor_address = db.Column(db.String(300))

    ngo_latitude = db.Column(db.Float)
    ngo_longitude = db.Column(db.Float)

    freshness = db.Column(db.String(50))

    waste_risk = db.Column(db.String(50))

    recommended_ngo = db.Column(db.String(100))

    assigned_volunteer = db.Column(db.String(100))

    delivery_status = db.Column(
    db.String(50),
    default="Waiting")

    status = db.Column(db.String(50), default="Pending")

class Volunteer(db.Model):

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

    name = db.Column(db.String(100))

    phone = db.Column(db.String(20))

    vehicle = db.Column(db.String(50))

    latitude = db.Column(db.Float)

    longitude = db.Column(db.Float)

    availability = db.Column(db.String(20), default="Available")   

class Delivery(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    donation_id = db.Column(db.Integer)

    volunteer_name = db.Column(db.String(100))

    status = db.Column(db.String(50), default="Assigned") 

class Ngo(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

    ngo_name = db.Column(db.String(100))

    latitude = db.Column(db.Float)

    longitude = db.Column(db.Float)

    contact = db.Column(db.String(20))           

# -------------------------
# Routes
# -------------------------

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email, password=password).first()

        if not user:
            return "Invalid Login"

        session['role'] = user.role.lower()
        session['user_id'] = user.id

        if user.role.lower() == "donor":
            return redirect('/donor')

        elif user.role.lower() == "ngo":
            return redirect('/ngo')

        elif user.role.lower() == "volunteer":
            return redirect('/volunteer')

        return "Unknown role"

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        try:
            name = request.form['name']
            email = request.form['email']
            password = request.form['password']
            role = request.form['role']

            user = User(
                name=name,
                email=email,
                password=password,
                role=role
            )

            db.session.add(user)
            db.session.commit()

            return "Registration Successful"

        except Exception as e:
            db.session.rollback()
            return "Email already exists! Try another email."

    return render_template('register.html')

@app.route('/volunteer_register',
methods=['GET','POST'])

def volunteer_register():

    if request.method == 'POST':

        user = User.query.get(session['user_id'])

    volunteer = Volunteer(
    user_id=user.id,
    name=user.name,
    phone=request.form['phone'],
    vehicle=request.form['vehicle'],
    latitude=12.9716,
    longitude=77.5946
)
    db.session.add(volunteer)

    db.session.commit()

    return "Volunteer Registered"

    return render_template(
        'volunteer_register.html'
    )

from models.waste_prediction_ai import predict_waste_risk

@app.context_processor
def inject_user():
    return dict(session=session)

@app.route('/donor', methods=['GET','POST'])
def donor():

    if 'role' not in session or session.get('role') != "donor":
        return redirect('/login')

    freshness = None
    waste_risk = None
    priority = None
    recommended_ngo = None

    if request.method == 'POST':

        food_name = request.form['food_name']
        quantity = int(request.form['quantity'])
        donor_name = request.form['donor_name']
        donor_phone = request.form['donor_phone']
        donor_address = request.form['donor_address']
       

        file = request.files['image']
        import uuid
        filename = str(uuid.uuid4()) + "_" + file.filename

        UPLOAD_FOLDER = os.path.join("static", "uploads")
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)

        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)

        freshness = predict_freshness(filepath)
        waste_risk = predict_waste_risk(freshness, quantity)

        priority = "High" if "High" in waste_risk else "Medium" if "Medium" in waste_risk else "Low"

        ngos = Ngo.query.all()
        recommended_ngo = ngos[0].ngo_name if ngos else "No NGOs Available"

    
        donation = Donation(
            food_name=food_name,
            quantity=quantity,
            donor_name=donor_name,
            donor_phone=donor_phone,
            donor_address=donor_address,
            ngo_latitude=12.9352,
            ngo_longitude=77.6245,
            image=filename,
            freshness=freshness,
            waste_risk=waste_risk,
            recommended_ngo=recommended_ngo
        )

        db.session.add(donation)
        db.session.commit()

        return redirect('/donor?submitted=1')

    return render_template(
        "donor.html",
        freshness=freshness,
        waste_risk=waste_risk,
        priority=priority,
        recommended_ngo=recommended_ngo
    )

@app.route("/api/donations")
def get_donations():

    donations = Donation.query.all()
    data = []

    for d in donations:

        volunteer = Volunteer.query.filter_by(
            name=d.assigned_volunteer
        ).first()

        data.append({
            "food": d.food_name,
            "donor": d.donor_name,

            "donor_lat": d.ngo_latitude or 12.9352,
            "donor_lng": d.ngo_longitude or 77.6245,

            "volunteer_lat": volunteer.latitude if volunteer else 12.9716,
            "volunteer_lng": volunteer.longitude if volunteer else 77.5946,

            "status": d.status
        })

    return jsonify(data)

@app.route('/ngo')
def ngo():

    if session.get('role') != "ngo":
        return redirect('/login')

    user = User.query.get(session['user_id'])

    ngo_profile = Ngo.query.filter_by(ngo_name=user.name).first()

    status = request.args.get('status')

    if status:
        donations = Donation.query.filter_by(status=status).all()
    else:
        donations = Donation.query.all()

    return render_template(
        "ngo.html",
        ngo_name=user.name,
        ngo_profile=ngo_profile,
        donations=donations
    )
    

@app.route('/accept/<int:id>')
def accept(id):

    donation = db.session.get(Donation, id)

    if not donation:
        return "Donation not found", 404

    donation.status = "Accepted"

    volunteers = Volunteer.query.filter_by(availability="Available").all()

    donor_location = (12.9716, 77.5946)

    assigned_volunteer = assign_volunteer(donor_location, volunteers)

    if assigned_volunteer and "name" in assigned_volunteer:
        donation.assigned_volunteer = assigned_volunteer["name"]

    db.session.commit()

    return redirect('/ngo')

@app.route('/reject/<int:id>')
def reject(id):

    donation = db.session.get(Donation, id)

    if donation:
        donation.status = "Rejected"
        db.session.commit()

    return redirect('/ngo')

@app.route('/pickup/<int:id>')
def pickup(id):

    donation = db.session.get(Donation, id)

    if donation:
        donation.delivery_status = "Picked Up"
        db.session.commit()

    return redirect('/volunteer')

@app.route('/deliver/<int:id>')
def deliver(id):

    donation = db.session.get(Donation, id)

    if donation:
        donation.delivery_status = "Delivered"
        db.session.commit()

    return redirect('/volunteer')

@app.route('/volunteer')
def volunteer():

    if session.get('role') != "volunteer":
        return redirect('/login')

    user = User.query.get(session['user_id'])

    volunteer_profile = Volunteer.query.filter_by(name=user.name).first()

    donations = Donation.query.filter_by(status="Accepted").all()

    return render_template(
        'volunteer.html',
        volunteer_name=user.name,
        volunteer_profile=volunteer_profile,
        donations=donations
    )
from flask import jsonify

@app.route("/api/volunteers")
def get_volunteers():

    volunteers = Volunteer.query.all()

    data = []

    for v in volunteers:

        data.append({
            "name": v.name,
            "lat": v.latitude,
            "lng": v.longitude
        })

    return jsonify(data)                                                                            

@app.route("/api/volunteer_map")
def volunteer_map():

    donations = Donation.query.filter_by(status="Accepted").all()

    data = []

    for d in donations:

        data.append({
            "id": d.id,
            "food": d.food_name,
            "donor_name": d.donor_name,

            # FIXED SAFE VALUES
            "donor_lat": d.ngo_latitude,
            "donor_lng": d.ngo_longitude,

            "ngo_lat": d.ngo_latitude,
            "ngo_lng": d.ngo_longitude,

            "status": d.status,
            "volunteer": d.assigned_volunteer
        })

    return jsonify(data)
    
@socketio.on("send_location")
def handle_location(data):

    vid = data.get("id")
    lat = data.get("lat")
    lng = data.get("lng")

    if not vid or lat is None or lng is None:
        return

    volunteer_locations[vid] = {
        "lat": lat,
        "lng": lng
    }

    emit("update_locations", volunteer_locations, broadcast=True)
import random

@app.route('/simulate-move')
def simulate_move():

    volunteers = Volunteer.query.all()

    for v in volunteers:
        v.latitude += random.uniform(-0.001, 0.001)
        v.longitude += random.uniform(-0.001, 0.001)

    db.session.commit()

    return {"status": "moved"}
# -------------------------
# Create Database
# -------------------------
@app.route("/map")
def map_page():
    return render_template("map.html")

@app.route('/admin')
def admin():
    if session.get('role') != "admin":
        return redirect('/login')

    total_users = User.query.count()
    total_donations = Donation.query.count()
    total_volunteers = Volunteer.query.count()

    pending = Donation.query.filter_by(status="Pending").count()
    accepted = Donation.query.filter_by(status="Accepted").count()
    rejected = Donation.query.filter_by(status="Rejected").count()

    return render_template(
        'admin.html',
        total_users=total_users,
        total_donations=total_donations,
        total_volunteers=total_volunteers,
        pending=pending,
        accepted=accepted,
        rejected=rejected
    )
@app.route('/debug')
def debug():
    donations = Donation.query.all()
    return {
        "count": len(donations),
        "data": [
            {
                "id": d.id,
                "food": d.food_name,
                "status": d.status
            } for d in donations
        ]
    }
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


def create_tables():
    with app.app_context():
        db.create_all()
        print("Tables created successfully!")


if __name__ == "__main__":
    socketio.run(app, debug=True)