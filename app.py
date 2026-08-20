from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from flask_pymongo import PyMongo
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from bson.objectid import ObjectId
import os
import time
from datetime import datetime

app = Flask(__name__)
app.secret_key = "super_secret_kitchen_key"

# --- CONFIGURATION ---
app.config["MONGO_URI"] = "mongodb://localhost:27017/cookbookDB"
mongo = PyMongo(app)

# Upload folders
UPLOAD_FOLDER = 'static/uploads'
PROFILE_FOLDER = 'static/uploads/profiles'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['PROFILE_FOLDER'] = PROFILE_FOLDER
# Ensure folders exist
for folder in [app.config['UPLOAD_FOLDER'], app.config['PROFILE_FOLDER']]:
    if not os.path.exists(folder):
        os.makedirs(folder)

# --- HELPER FUNCTIONS ---
def get_community_stats():
    return {
        "total_recipes": mongo.db.recipes.count_documents({}),
        "total_users": mongo.db.users.count_documents({}),
        "total_cuisines": len(mongo.db.recipes.distinct("cuisine"))
    }
def get_top_creators(limit=5):
    all_users = list(mongo.db.users.find())
    # Sort by number of followers
    sorted_users = sorted(all_users, key=lambda x: len(x.get('followers', [])), reverse=True)
    return sorted_users[:limit]

# --- 1. CORE ROUTES ---
@app.route('/')
def index():
    recipes = list(mongo.db.recipes.find().sort("created_at", -1).limit(12))
    stats = get_community_stats()
    top_creators = get_top_creators()
    unread_count = 0
    if 'user' in session:
        unread_count = mongo.db.messages.count_documents({"recipient": session['user'], "read": False})
    tips = ["Use fresh herbs.", "Preheat your oven.", "Mise en place is key.", "Rest your meat."]
    daily_tip = tips[stats['total_recipes'] % len(tips)] if stats['total_recipes'] > 0 else tips[0]
    return render_template('index.html', 
                           recipes=recipes, 
                           stats=stats, 
                           top_creators=top_creators, 
                           daily_tip=daily_tip, 
                           unread_count=unread_count)

@app.route('/explore')
def explore():
    query = request.args.get('search', '').strip()
    mode = request.args.get('mode', 'recipes')  
    cuisine_filter = request.args.get('cuisine', '')
    cuisines = mongo.db.recipes.distinct("cuisine")
    results = []
    if mode == 'chefs':
        user_filter = {}
        if query:
            user_filter["$or"] = [
                {"username": {"$regex": query, "$options": "i"}},
                {"display_name": {"$regex": query, "$options": "i"}}
            ]
        results = list(mongo.db.users.find(user_filter))
    else:
        recipe_filter = {}
        if query:
            recipe_filter["$or"] = [
                {"title": {"$regex": query, "$options": "i"}},
                {"author": {"$regex": query, "$options": "i"}},
                {"ingredients": {"$regex": query, "$options": "i"}}
            ]
        if cuisine_filter:
            recipe_filter["cuisine"] = cuisine_filter
        sort_val = request.args.get('sort', 'newest')
        sort_key = "created_at" if sort_val == "newest" else "likes"
        results = list(mongo.db.recipes.find(recipe_filter).sort(sort_key, -1))
    return render_template('explore.html', results=results, cuisines=cuisines, query=query, mode=mode)

# --- 2. UPDATED CONNECTIONS & CHEFS LIST ---
@app.route('/chefs')
@app.route('/chefs/<username>')
def chefs_list(username=None):
    filter_type = request.args.get('filter')
    # Use the URL username, or the session user if visiting general 'Connections'
    target_username = username if username else session.get('user')
    query = {}
    title = "World Class Chefs" # Default global title
    if target_username:
        # Fetch the user document of the person who OWNS the list
        owner_data = mongo.db.users.find_one({"username": target_username})
        if owner_data:
            # Use Display Name if it exists, otherwise fallback to capitalized username
            friendly_name = owner_data.get('display_name') or target_username.capitalize()
            if filter_type == 'following':
                query = {"username": {"$in": owner_data.get('following', [])}}
                title = f"Chefs {friendly_name} Follows"
            elif filter_type == 'followers':
                query = {"username": {"$in": owner_data.get('followers', [])}}
                title = f"Followers of {friendly_name}"
    # Fetch the list of chefs based on the query above
    chefs_cursor = mongo.db.users.find(query)
    chefs = list(chefs_cursor)
    # Sort by follower count for ranking
    sorted_chefs = sorted(chefs, key=lambda x: len(x.get('followers', [])), reverse=True)
    # Attach recipe counts for the UI badges
    for chef in sorted_chefs:
        chef['recipe_count'] = mongo.db.recipes.count_documents({"author": chef['username']})
    return render_template('chefs.html', chefs=sorted_chefs, title=title)

# --- 3. AUTHENTICATION ---
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        raw_username = request.form.get('username').strip()
        username = raw_username.lower().replace(" ", "-")
        email = request.form.get('email', '').strip().lower()
        if mongo.db.users.find_one({"$or": [{"username": username}, {"email": email}]}):
            flash('Chef name or Email already exists!', 'danger')
            return redirect(url_for('signup'))
        mongo.db.users.insert_one({
            'username': username,
            'email': email,
            'password': generate_password_hash(request.form.get('password')),
            'display_name': raw_username,
            'profile_pic': None,
            'following': [],
            'followers': [],
            'specialty': 'Home Cook',
            'bio': "Just joined the KitchenShare community!",
            'created_at': datetime.now()
        })
        flash('Welcome! Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username_input = request.form.get('username').strip().lower().replace(" ", "-")
        user = mongo.db.users.find_one({"username": username_input}) 
        if user and check_password_hash(user['password'], request.form.get('password')):
            session['user'] = user['username']
            session['profile_pic'] = user.get('profile_pic')
            flash(f"Welcome back, Chef {user['display_name']}!", 'success')
            return redirect(url_for('index'))
        flash("Invalid credentials.", 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("You have left the kitchen.", 'info')
    return redirect(url_for('index'))

# --- 4. PROFILES & SOCIAL ---
@app.route('/chef/<username>')
@app.route('/profile/<username>')
def public_profile(username):
    chef = mongo.db.users.find_one({"username": username})
    if not chef:
        abort(404)  
    recipes = list(mongo.db.recipes.find({"author": username}).sort("created_at", -1))
    is_following = False
    if 'user' in session:
        viewer = mongo.db.users.find_one({"username": session['user']})
        if viewer:
            is_following = username in viewer.get('following', [])
    return render_template('public_profile.html', 
                           chef=chef, 
                           recipes=recipes, 
                           is_following=is_following)

@app.route('/follow/<target_username>')
def follow_user(target_username):
    if 'user' not in session: return redirect(url_for('login'))
    me = session['user']
    if me == target_username: return redirect(request.referrer)
    user_data = mongo.db.users.find_one({"username": me})
    if target_username in user_data.get('following', []):
        mongo.db.users.update_one({"username": me}, {"$pull": {"following": target_username}})
        mongo.db.users.update_one({"username": target_username}, {"$pull": {"followers": me}})
    else:
        mongo.db.users.update_one({"username": me}, {"$addToSet": {"following": target_username}})
        mongo.db.users.update_one({"username": target_username}, {"$addToSet": {"followers": me}})
    return redirect(request.referrer)

# --- 5. DASHBOARD & SETTINGS ---
@app.route('/dashboard')
def dashboard():
    if 'user' not in session: return redirect(url_for('login'))
    user_data = mongo.db.users.find_one({"username": session['user']})
    user_recipes = list(mongo.db.recipes.find({"author": session['user']}))
    unread_count = mongo.db.messages.count_documents({"recipient": session['user'], "read": False})
    # Calculate counts for the sidebar stats
    follower_count = len(user_data.get('followers', []))
    following_count = len(user_data.get('following', []))
    return render_template('dashboard.html', 
                           user_recipes=user_recipes, 
                           user=user_data,
                           unread_count=unread_count,
                           follower_count=follower_count,
                           following_count=following_count)

@app.route('/settings')
def settings():
    if 'user' not in session: return redirect(url_for('login'))
    user_data = mongo.db.users.find_one({"username": session['user']})
    return render_template('settings.html', user=user_data)

@app.route('/update_profile', methods=['POST'])
def update_profile():
    if 'user' not in session: return redirect(url_for('login'))
    user = mongo.db.users.find_one({"username": session['user']})
    update_data = {
        "display_name": request.form.get('display_name'),
        "specialty": request.form.get('specialty'),
        "bio": request.form.get('bio'),
        "email": request.form.get('email')
    }
    if 'profile_pic' in request.files:
        file = request.files['profile_pic']
        if file and file.filename != '':
            if user.get('profile_pic'):
                old_path = os.path.join(app.config['PROFILE_FOLDER'], user['profile_pic'])
                if os.path.exists(old_path):
                    try: os.remove(old_path)
                    except: pass
            ext = file.filename.rsplit('.', 1)[1].lower()
            filename = secure_filename(f"profile_{session['user']}_{int(time.time())}.{ext}")
            file.save(os.path.join(app.config['PROFILE_FOLDER'], filename))    
            update_data["profile_pic"] = filename
            session['profile_pic'] = filename 
    mongo.db.users.update_one({"username": session['user']}, {"$set": update_data})
    flash("Kitchen Profile Updated!", "success")
    return redirect(url_for('dashboard'))

# --- 6. RECIPES ---
@app.route('/recipe/<recipe_id>')
def recipe_detail(recipe_id):
    try:
        recipe = mongo.db.recipes.find_one({"_id": ObjectId(recipe_id)})
        if not recipe: 
            abort(404)
        # Ensure your recipe.html template uses {{ recipe.description }} 
        # and {% for ing in recipe.ingredients %}
        return render_template('recipe.html', recipe=recipe)
    except:
        abort(404)

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if 'user' not in session: 
        return redirect(url_for('login')) 
    if request.method == 'POST':
        file = request.files.get('recipe_image')
        filename = ""
        if file and file.filename != '':
            filename = secure_filename(f"recipe_{int(time.time())}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
        # FIX: Ensure keys match the Edit route and the Template
        mongo.db.recipes.insert_one({
            "title": request.form.get('title'),
            "cuisine": request.form.get('cuisine'),
            "ingredients": request.form.getlist('ingredients'), # Added list support
            "description": request.form.get('description'),    # Saved as description
            "image_url": filename,
            "author": session['user'],
            "likes": 0, 
            "liked_by": [], 
            "comments": [],
            "created_at": datetime.now()
        })
        flash("Masterpiece published!", 'success')
        return redirect(url_for('dashboard'))
    return render_template('upload.html')

@app.route('/edit_recipe/<recipe_id>', methods=['GET', 'POST'])
def edit_recipe(recipe_id):
    if 'user' not in session: 
        return redirect(url_for('login'))    
    recipe = mongo.db.recipes.find_one({"_id": ObjectId(recipe_id)})
    if not recipe or recipe['author'] != session['user']: 
        abort(403)
    if request.method == 'POST':
        update_data = {
            "title": request.form.get('title'),
            "cuisine": request.form.get('cuisine'),
            "ingredients": request.form.getlist('ingredients'), # Crucial for dynamic lists
            "description": request.form.get('description')     # Matches updated HTML
        }   
        file = request.files.get('image') # Matches updated HTML
        if file and file.filename != '':
            filename = secure_filename(f"recipe_{int(time.time())}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            update_data["image_url"] = filename        
        mongo.db.recipes.update_one({"_id": ObjectId(recipe_id)}, {"$set": update_data})
        flash("Recipe updated!", "success")
        return redirect(url_for('dashboard'))
    return render_template('edit_recipe.html', recipe=recipe)

@app.route('/delete_recipe/<recipe_id>')
def delete_recipe(recipe_id):
    if 'user' not in session: return redirect(url_for('login'))
    recipe = mongo.db.recipes.find_one({"_id": ObjectId(recipe_id)})
    if not recipe or recipe['author'] != session['user']: abort(403)

    if recipe.get('image_url'):
        try: os.remove(os.path.join(app.config['UPLOAD_FOLDER'], recipe['image_url']))
        except: pass
    mongo.db.recipes.delete_one({"_id": ObjectId(recipe_id)})
    flash("Recipe removed from your kitchen.", "info")
    return redirect(url_for('dashboard'))

@app.route('/like_recipe/<recipe_id>')
def like_recipe(recipe_id):
    if 'user' not in session: return redirect(url_for('login'))
    user = session['user']
    recipe = mongo.db.recipes.find_one({"_id": ObjectId(recipe_id)})
    if user in recipe.get('liked_by', []):
        mongo.db.recipes.update_one({"_id": ObjectId(recipe_id)}, {"$pull": {"liked_by": user}, "$inc": {"likes": -1}})
    else:
        mongo.db.recipes.update_one({"_id": ObjectId(recipe_id)}, {"$addToSet": {"liked_by": user}, "$inc": {"likes": 1}})
    return redirect(request.referrer)

@app.route('/add_comment/<recipe_id>', methods=['POST'])
def add_comment(recipe_id):
    if 'user' not in session: return redirect(url_for('login'))
    comment = {
        "user": session['user'],
        "text": request.form.get('comment_text'),
        "date": datetime.now()
    }
    mongo.db.recipes.update_one({"_id": ObjectId(recipe_id)}, {"$push": {"comments": comment}})
    flash("Review posted!", "success")
    return redirect(url_for('recipe_detail', recipe_id=recipe_id))

# --- 7. MESSAGING & INBOX ---
@app.route('/inbox')
@app.route('/inbox/<chat_with>')
def inbox(chat_with=None):
    if 'user' not in session: 
        return redirect(url_for('login'))
    me = session['user']
    # 1. Fetch ALL messages involving me to build the contact list
    all_msgs = list(mongo.db.messages.find({
        "$or": [{"sender": me}, {"recipient": me}]
    }).sort("timestamp", -1)) # Sort by newest first
    # 2. Extract unique contacts (the other person in the conversation)
    contact_set = set()
    for m in all_msgs:
        other_person = m['sender'] if m['sender'] != me else m['recipient']
        contact_set.add(other_person)
    contacts = sorted(list(contact_set))
    active_chat_messages = []
    # 3. If a specific chat is selected, load those messages
    if chat_with:
        active_chat_messages = list(mongo.db.messages.find({
            "$or": [
                {"sender": me, "recipient": chat_with}, 
                {"sender": chat_with, "recipient": me}
            ]
        }).sort("timestamp", 1)) # Chronological order for chat
        # 4. Mark incoming messages as read
        mongo.db.messages.update_many(
            {"sender": chat_with, "recipient": me, "read": False}, 
            {"$set": {"read": True}}
        )
        # 5. Add chat_with to contacts if they aren't there yet (first message)
        if chat_with not in contacts:
            contacts.append(chat_with)
            contacts.sort()
    return render_template('inbox.html', 
                           contacts=contacts, 
                           active_chat_messages=active_chat_messages, 
                           chat_with=chat_with)

@app.route('/send_direct_message/<recipient_username>', methods=['POST'])
def send_direct_message(recipient_username):
    if 'user' not in session: 
        return redirect(url_for('login'))
    # Changed from 'message_content' to 'content' to match your HTML
    content = request.form.get('content')
    if recipient_username and content and content.strip():
        mongo.db.messages.insert_one({
            "sender": session['user'], 
            "recipient": recipient_username, 
            "content": content.strip(),
            "timestamp": datetime.now(), 
            "read": False
        })
    return redirect(url_for('inbox', chat_with=recipient_username))

if __name__ == '__main__':
    app.run(debug=True)