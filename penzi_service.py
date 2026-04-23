"""
Penzi Dating Service — Conversation Engine

Implements the full 9-step Penzi SMS flow:
1. Activation (PENZI)
2. Registration (start#name#age#gender#county#town)
3. Details (details#education#profession#maritalStatus#religion#ethnicity)
4. Self-description (MYSELF ...)
5. Match request (match#ageRange#town)
6. Next (NEXT — paginate matches)
7. More details (send phone number)
8. Describe (DESCRIBE <phone>)
9. Confirmation (YES)
"""

import re
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func
from models import User, Message

PENZI_PHONE = "22141"

# In-memory session state per phone number
# Tracks: registration step, last match query params, pagination offset
_user_state: dict[str, dict] = {}


def _get_state(phone: str) -> dict:
    if phone not in _user_state:
        _user_state[phone] = {
            "step": None,
            "match_gender": None,
            "match_age_min": None,
            "match_age_max": None,
            "match_town": None,
            "match_offset": 0,
            "interested_phone": None,  # phone of person who expressed interest in this user
        }
    return _user_state[phone]


def _log_message(db: Session, sender: str, receiver: str, content: str,
                 msg_type: str, direction: str):
    msg = Message(
        sender_phone=sender,
        receiver_phone=receiver,
        message_content=content,
        message_type=msg_type,
        direction=direction,
    )
    db.add(msg)
    db.commit()


def _get_user(db: Session, phone: str) -> User | None:
    return db.query(User).filter(User.phone_number == phone).first()


def _opposite_gender(gender: str) -> str:
    return "Female" if gender == "Male" else "Male"


def _build_match_query(db: Session, target_gender: str, age_min: int,
                       age_max: int, town: str, exclude_phone: str):
    """Build the match query filtering by gender, age range, and town/county.
    
    Matches on BOTH town and county (case-insensitive) so users in the
    same county but different towns can still find each other.
    """
    return db.query(User).filter(
        User.gender == target_gender,
        User.age.between(age_min, age_max),
        or_(
            User.town.ilike(f"%{town}%"),
            User.county.ilike(f"%{town}%"),
        ),
        User.phone_number != exclude_phone,
    )


def _format_match_list(matches: list[User]) -> str:
    """Format a list of matched users into a readable string."""
    lines = []
    for m in matches:
        line = f"{m.name} aged {m.age}, {m.county}, {m.town}, {m.phone_number}"
        lines.append(line)
    return ". ".join(lines)


def process_message(db: Session, phone_number: str, message: str) -> list[dict]:
    """
    Process an incoming message and return a list of replies.
    Each reply is {"reply": str, "message_type": str}.
    """
    text = message.strip()
    upper = text.upper()
    state = _get_state(phone_number)
    user = _get_user(db, phone_number)

    # --- 1. ACTIVATION ---
    if upper == "PENZI":
        _log_message(db, phone_number, PENZI_PHONE, text, "ACTIVATION", "INCOMING")

        reply = (
            "Welcome to our dating service with 6000 potential dating partners! "
            "To register SMS start#name#age#gender#county#town to 22141. "
            "E.g., start#John Doe#25#Male#Nairobi#Westlands"
        )
        _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
        state["step"] = "ACTIVATED"
        return [{"reply": reply, "message_type": "SYSTEM"}]

    # --- 2. REGISTRATION ---
    if upper.startswith("START#"):
        _log_message(db, phone_number, PENZI_PHONE, text, "REGISTRATION", "INCOMING")

        parts = text.split("#")
        if len(parts) != 6:
            reply = "Invalid format. Please SMS start#name#age#gender#county#town to 22141."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        _, name, age_str, gender, county, town = parts
        name = name.strip()
        gender = gender.strip().capitalize()
        county = county.strip()
        town = town.strip()

        try:
            age = int(age_str.strip())
        except ValueError:
            reply = "Invalid age. Please provide a valid number."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        if age < 18:
            reply = "You must be at least 18 years old to register."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        if gender not in ("Male", "Female"):
            reply = "Gender must be either Male or Female."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        # Check if user already exists
        if user:
            reply = f"You are already registered as {user.name}. SMS details#levelOfEducation#profession#maritalStatus#religion#ethnicity to 22141."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        new_user = User(
            phone_number=phone_number,
            name=name,
            age=age,
            gender=gender,
            county=county,
            town=town,
        )
        db.add(new_user)
        db.commit()

        first_name = name.split()[0]
        reply = (
            f"Your profile has been created successfully {first_name}. "
            "SMS details#levelOfEducation#profession#maritalStatus#religion#ethnicity to 22141. "
            "E.g., details#Graduate#Engineer#Single#Christian#Kikuyu"
        )
        _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
        state["step"] = "REGISTERED"
        return [{"reply": reply, "message_type": "SYSTEM"}]

    # --- 3. DETAILS ---
    if upper.startswith("DETAILS#"):
        _log_message(db, phone_number, PENZI_PHONE, text, "DETAILS", "INCOMING")

        if not user:
            reply = "You are not registered yet. SMS start#name#age#gender#county#town to 22141 first."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        parts = text.split("#")
        if len(parts) != 6:
            reply = "Invalid format. SMS details#levelOfEducation#profession#maritalStatus#religion#ethnicity to 22141."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        _, education, profession, marital, religion, ethnicity = parts

        user.level_of_education = education.strip()
        user.profession = profession.strip()
        user.marital_status = marital.strip()
        user.religion = religion.strip()
        user.ethnicity = ethnicity.strip()
        db.commit()

        reply = (
            "This is the last stage of registration. "
            "SMS a brief description of yourself to 22141 starting with the word MYSELF. "
            "E.g., MYSELF I am a fun-loving person who enjoys adventures."
        )
        _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
        state["step"] = "DETAILS_DONE"
        return [{"reply": reply, "message_type": "SYSTEM"}]

    # --- 4. SELF-DESCRIPTION ---
    if upper.startswith("MYSELF"):
        _log_message(db, phone_number, PENZI_PHONE, text, "SELF_DESCRIPTION", "INCOMING")

        if not user:
            reply = "You are not registered yet. SMS start#name#age#gender#county#town to 22141 first."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        description = text[6:].strip()  # Remove "MYSELF" prefix
        if not description:
            reply = "Please provide a description after MYSELF. E.g., MYSELF I am tall, adventurous and kind."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        user.self_description = description
        db.commit()

        reply = (
            "You are now registered for dating. "
            "To search for a MPENZI, SMS match#age#town to 22141. "
            "E.g., match#25-30#Nairobi"
        )
        _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
        state["step"] = "FULLY_REGISTERED"
        return [{"reply": reply, "message_type": "SYSTEM"}]

    # --- 5. MATCH REQUEST ---
    if upper.startswith("MATCH#"):
        _log_message(db, phone_number, PENZI_PHONE, text, "MATCH_REQUEST", "INCOMING")

        if not user:
            reply = "You are not registered yet. SMS start#name#age#gender#county#town to 22141 first."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        parts = text.split("#")
        if len(parts) != 3:
            reply = "Invalid format. SMS match#ageRange#town to 22141. E.g., match#25-30#Nairobi"
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        age_range = parts[1].strip()
        town = parts[2].strip()

        # Parse age range — supports both "25-30" and single age "25"
        age_range_match = re.match(r"(\d+)\s*-\s*(\d+)", age_range)
        single_age_match = re.match(r"^(\d+)$", age_range)

        if age_range_match:
            age_min = int(age_range_match.group(1))
            age_max = int(age_range_match.group(2))
        elif single_age_match:
            # Single age: search ±5 years
            target_age = int(single_age_match.group(1))
            age_min = max(18, target_age - 5)
            age_max = target_age + 5
        else:
            reply = "Invalid age range. Use format like 25-30 or just 25."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        # Ensure min <= max
        if age_min > age_max:
            age_min, age_max = age_max, age_min

        target_gender = _opposite_gender(user.gender)

        # Store match params for pagination
        state["match_gender"] = target_gender
        state["match_age_min"] = age_min
        state["match_age_max"] = age_max
        state["match_town"] = town
        state["match_offset"] = 0

        # Build query and count matches
        query = _build_match_query(db, target_gender, age_min, age_max, town, phone_number)
        match_count = query.count()

        gender_word = "ladies" if target_gender == "Female" else "men"

        replies = []

        if match_count == 0:
            reply = f"No {gender_word} matched your criteria in {town} aged {age_min}-{age_max}. Try different criteria."
            _log_message(db, PENZI_PHONE, phone_number, reply, "MATCH_RESULT", "OUTGOING")
            replies.append({"reply": reply, "message_type": "MATCH_RESULT"})
            return replies

        count_reply = (
            f"We have {match_count} {gender_word} who match your choice! "
            "We will send you details of 3 of them shortly. Send NEXT to receive more."
        )
        _log_message(db, PENZI_PHONE, phone_number, count_reply, "MATCH_RESULT", "OUTGOING")
        replies.append({"reply": count_reply, "message_type": "MATCH_RESULT"})

        # Fetch first 3
        matches = query.order_by(User.created_at.desc()).limit(3).offset(0).all()

        if matches:
            match_reply = _format_match_list(matches) + ". Send NEXT to 22141 to receive more."
            _log_message(db, PENZI_PHONE, phone_number, match_reply, "MATCH_RESULT", "OUTGOING")
            replies.append({"reply": match_reply, "message_type": "MATCH_RESULT"})
            state["match_offset"] = 3

        return replies

    # --- 6. NEXT ---
    if upper == "NEXT":
        _log_message(db, phone_number, PENZI_PHONE, text, "NEXT", "INCOMING")

        if not state.get("match_gender"):
            reply = "No active match search. SMS match#ageRange#town to 22141 to search."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        query = _build_match_query(
            db, state["match_gender"], state["match_age_min"],
            state["match_age_max"], state["match_town"], phone_number
        )
        matches = query.order_by(User.created_at.desc()).limit(3).offset(state["match_offset"]).all()

        if not matches:
            reply = "No more matches found. Try a new search with match#ageRange#town."
            _log_message(db, PENZI_PHONE, phone_number, reply, "MATCH_RESULT", "OUTGOING")
            return [{"reply": reply, "message_type": "MATCH_RESULT"}]

        reply = _format_match_list(matches) + ". Send NEXT for more."
        _log_message(db, PENZI_PHONE, phone_number, reply, "MATCH_RESULT", "OUTGOING")
        state["match_offset"] += 3
        return [{"reply": reply, "message_type": "MATCH_RESULT"}]

    # --- 8. DESCRIBE ---
    if upper.startswith("DESCRIBE"):
        _log_message(db, phone_number, PENZI_PHONE, text, "DESCRIBE", "INCOMING")

        parts = text.split()
        if len(parts) < 2:
            reply = "Please specify a phone number. E.g., DESCRIBE 0722010203"
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        target_phone = parts[1].strip()
        target_user = _get_user(db, target_phone)

        if not target_user:
            reply = f"No user found with phone number {target_phone}."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        desc = target_user.self_description or "No description provided"
        reply = f"{target_user.name} describes themselves as: {desc}"
        _log_message(db, PENZI_PHONE, phone_number, reply, "DESCRIBE", "OUTGOING")
        return [{"reply": reply, "message_type": "DESCRIBE"}]

    # --- 9. CONFIRMATION (YES) ---
    if upper == "YES":
        _log_message(db, phone_number, PENZI_PHONE, text, "CONFIRMATION", "INCOMING")

        # Check in-memory state first — this is set when someone requests
        # this user's details (step 7)
        interested_phone = state.get("interested_phone")

        # Fallback: check database for most recent interest notification
        if not interested_phone:
            interest_msg = db.query(Message).filter(
                Message.receiver_phone == phone_number,
                Message.message_type == "INTEREST_NOTIFICATION",
            ).order_by(Message.created_at.desc()).first()

            if interest_msg:
                # Extract the requester's phone from the message content
                # The notification message contains the requester's info
                # We need to find who sent the MORE_DETAILS request for this phone
                more_details_msg = db.query(Message).filter(
                    Message.message_type == "MORE_DETAILS",
                    Message.direction == "INCOMING",
                ).order_by(Message.created_at.desc()).all()

                for msg in more_details_msg:
                    # The message_content is the target phone number
                    if msg.message_content.strip() == phone_number:
                        interested_phone = msg.sender_phone
                        break

        if not interested_phone:
            reply = "No pending interest requests. Keep exploring matches!"
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        requester = _get_user(db, interested_phone)
        if not requester:
            reply = "Could not find the interested person's profile. Try searching for matches."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        # Build the requester's profile summary
        profile_parts = [
            f"{requester.name} aged {requester.age}",
            f"{requester.county} County",
            f"{requester.town} town",
        ]
        if requester.level_of_education:
            profile_parts.append(requester.level_of_education.capitalize())
        if requester.profession:
            profile_parts.append(requester.profession.capitalize())
        if requester.marital_status:
            profile_parts.append(requester.marital_status)
        if requester.religion:
            profile_parts.append(requester.religion.capitalize())
        if requester.ethnicity:
            profile_parts.append(requester.ethnicity.capitalize())

        reply = ", ".join(profile_parts) + f". Send DESCRIBE {requester.phone_number} for more."
        _log_message(db, PENZI_PHONE, phone_number, reply, "CONFIRMATION", "OUTGOING")

        # Also notify the requester that this user accepted
        this_user = _get_user(db, phone_number)
        if this_user:
            req_first = requester.name.split()[0]
            this_first = this_user.name.split()[0]
            accept_notify = (
                f"Hi {req_first}, {this_first} has accepted your interest! "
                f"Their phone number is {phone_number}. "
                f"Send DESCRIBE {phone_number} to learn more about them."
            )
            _log_message(db, PENZI_PHONE, interested_phone, accept_notify, "MATCH_ACCEPTED", "OUTGOING")

        # Clear the interest tracking
        state["interested_phone"] = None

        return [{"reply": reply, "message_type": "CONFIRMATION"}]

    # --- 7. MORE DETAILS (phone number) ---
    # Check if the message looks like a phone number
    phone_pattern = re.match(r"^(0\d{9,12}|\+?\d{10,13})$", text.strip())
    if phone_pattern:
        target_phone = text.strip()
        # Log the actual phone number as the message content for later retrieval
        _log_message(db, phone_number, PENZI_PHONE, target_phone, "MORE_DETAILS", "INCOMING")

        if not user:
            reply = "You are not registered yet. SMS start#name#age#gender#county#town to 22141 first."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        target_user = _get_user(db, target_phone)

        if not target_user:
            reply = f"No user found with phone number {target_phone}."
            _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
            return [{"reply": reply, "message_type": "SYSTEM"}]

        replies = []

        # Send full profile
        profile_parts = [
            f"{target_user.name} aged {target_user.age}",
            f"{target_user.county} County",
            f"{target_user.town} town",
        ]
        if target_user.level_of_education:
            profile_parts.append(target_user.level_of_education.capitalize())
        if target_user.profession:
            profile_parts.append(target_user.profession.capitalize())
        if target_user.marital_status:
            profile_parts.append(target_user.marital_status)
        if target_user.religion:
            profile_parts.append(target_user.religion.capitalize())
        if target_user.ethnicity:
            profile_parts.append(target_user.ethnicity.capitalize())

        profile_reply = ", ".join(profile_parts) + f". Send DESCRIBE {target_phone} for more."
        _log_message(db, PENZI_PHONE, phone_number, profile_reply, "MORE_DETAILS", "OUTGOING")
        replies.append({"reply": profile_reply, "message_type": "MORE_DETAILS"})

        # Notify the target user about interest
        first_name = user.name.split()[0]
        gender_word = "man" if user.gender == "Male" else "woman"
        target_first = target_user.name.split()[0]

        notify = (
            f"Hi {target_first}, a {gender_word} called {first_name} is interested in you "
            f"and requested your details. They are aged {user.age} based in {user.town}. "
            f"Do you want to know more about them? Send YES to 22141"
        )
        _log_message(db, PENZI_PHONE, target_phone, notify, "INTEREST_NOTIFICATION", "OUTGOING")

        # Track who expressed interest — store on the TARGET's state so when
        # they reply YES we know who asked
        target_state = _get_state(target_phone)
        target_state["interested_phone"] = phone_number

        replies.append({"reply": f"📩 {target_first} has been notified of your interest!", "message_type": "SYSTEM"})

        return replies

    # --- UNKNOWN COMMAND ---
    _log_message(db, phone_number, PENZI_PHONE, text, "SYSTEM", "INCOMING")
    reply = (
        "Sorry, we didn't understand that command. Available commands:\n"
        "• PENZI — Activate service\n"
        "• start#name#age#gender#county#town — Register\n"
        "• details#education#profession#maritalStatus#religion#ethnicity — Add details\n"
        "• MYSELF <description> — Add self-description\n"
        "• match#ageRange#town — Search for matches\n"
        "• NEXT — See more matches\n"
        "• <phone number> — Get full profile\n"
        "• DESCRIBE <phone> — Get self-description\n"
        "• YES — Confirm interest"
    )
    _log_message(db, PENZI_PHONE, phone_number, reply, "SYSTEM", "OUTGOING")
    return [{"reply": reply, "message_type": "SYSTEM"}]
