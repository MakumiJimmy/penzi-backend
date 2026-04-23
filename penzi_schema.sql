-- =============================================
-- PENZI DATING SERVICE - PostgreSQL Schema
-- =============================================

-- 1) USERS TABLE
CREATE TABLE users (
    id              SERIAL PRIMARY KEY,
    phone_number    VARCHAR(15) NOT NULL UNIQUE,
    name            VARCHAR(100) NOT NULL,
    age             INTEGER NOT NULL CHECK (age >= 18),
    gender          VARCHAR(10) NOT NULL CHECK (gender IN ('Male', 'Female')),
    county          VARCHAR(50) NOT NULL,
    town            VARCHAR(50) NOT NULL,
    level_of_education VARCHAR(50),
    profession      VARCHAR(50),
    marital_status  VARCHAR(20),
    religion        VARCHAR(30),
    ethnicity       VARCHAR(30),
    self_description TEXT,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2) MESSAGES TABLE
CREATE TABLE messages (
    id              SERIAL PRIMARY KEY,
    sender_phone    VARCHAR(15) NOT NULL,
    receiver_phone  VARCHAR(15) NOT NULL,
    message_content TEXT NOT NULL,
    message_type    VARCHAR(30) NOT NULL CHECK (message_type IN (
        'ACTIVATION',
        'REGISTRATION',
        'DETAILS',
        'SELF_DESCRIPTION',
        'MATCH_REQUEST',
        'MATCH_RESULT',
        'NEXT',
        'MORE_DETAILS',
        'DESCRIBE',
        'INTEREST_NOTIFICATION',
        'CONFIRMATION',
        'SYSTEM'
    )),
    direction       VARCHAR(10) NOT NULL CHECK (direction IN ('INCOMING', 'OUTGOING')),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for faster lookups
CREATE INDEX idx_messages_sender ON messages(sender_phone);
CREATE INDEX idx_messages_receiver ON messages(receiver_phone);
CREATE INDEX idx_messages_type ON messages(message_type);
CREATE INDEX idx_users_gender ON users(gender);
CREATE INDEX idx_users_age ON users(age);
CREATE INDEX idx_users_town ON users(town);


-- =============================================
-- QUERIES FOR EACH STEP IN THE PENZI FLOW
-- =============================================

-- -----------------------------------------------
-- 1. SERVICE ACTIVATION (User sends any SMS)
-- -----------------------------------------------
-- Log the activation message
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('0722445566', '22141', 'PENZI', 'ACTIVATION', 'INCOMING');

-- Send welcome response
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('22141', '0722445566',
    'Welcome to our dating service with 6000 potential dating partners! To register SMS start#name#age#gender#county#town to 22141.',
    'SYSTEM', 'OUTGOING');


-- -----------------------------------------------
-- 2. USER REGISTRATION (start#name#age#gender#county#town)
-- -----------------------------------------------
-- Log the registration message
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('0722445566', '22141', 'start#Jamal Jalang''o#29#Male#Mombasa#Bamburi', 'REGISTRATION', 'INCOMING');

-- Insert user profile (initial registration)
INSERT INTO users (phone_number, name, age, gender, county, town)
VALUES ('0722445566', 'Jamal Jalang''o', 29, 'Male', 'Mombasa', 'Bamburi');

-- Send confirmation response
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('22141', '0722445566',
    'Your profile has been created successfully Jamal. SMS details#levelOfEducation#profession#maritalStatus#religion#ethnicity to 22141.',
    'SYSTEM', 'OUTGOING');


-- -----------------------------------------------
-- 3. DETAILS REGISTRATION (details#education#profession#maritalStatus#religion#ethnicity)
-- -----------------------------------------------
-- Log the details message
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('0722445566', '22141', 'details#graduate#accountant#divorced#muslim#somali', 'DETAILS', 'INCOMING');

-- Update user profile with additional details
UPDATE users
SET level_of_education = 'graduate',
    profession = 'accountant',
    marital_status = 'divorced',
    religion = 'muslim',
    ethnicity = 'somali'
WHERE phone_number = '0722445566';

-- Send prompt for self-description
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('22141', '0722445566',
    'This is the last stage of registration. SMS a brief description of yourself to 22141 starting with the word MYSELF.',
    'SYSTEM', 'OUTGOING');


-- -----------------------------------------------
-- 4. SELF-DESCRIPTION (MYSELF ...)
-- -----------------------------------------------
-- Log the self-description message
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('0722445566', '22141', 'MYSELF tall, dark and handsome', 'SELF_DESCRIPTION', 'INCOMING');

-- Update user with self-description
UPDATE users
SET self_description = 'tall, dark and handsome'
WHERE phone_number = '0722445566';

-- Send registration complete response
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('22141', '0722445566',
    'You are now registered for dating. To search for a MPENZI, SMS match#age#town to 22141.',
    'SYSTEM', 'OUTGOING');


-- -----------------------------------------------
-- 5. MATCH REQUEST (match#ageRange#town)
-- -----------------------------------------------
-- Log the match request
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('0722445566', '22141', 'match#26-30#Nairobi', 'MATCH_REQUEST', 'INCOMING');

-- Query to find matching users (opposite gender, age range, town)
-- This returns the count for the initial response
SELECT COUNT(*) AS match_count
FROM users
WHERE gender = 'Female'
  AND age BETWEEN 26 AND 30
  AND town ILIKE 'Nairobi'
  AND phone_number != '0722445566';

-- Query to fetch first 3 matching profiles
SELECT name, age, phone_number
FROM users
WHERE gender = 'Female'
  AND age BETWEEN 26 AND 30
  AND town ILIKE 'Nairobi'
  AND phone_number != '0722445566'
ORDER BY created_at DESC
LIMIT 3 OFFSET 0;

-- Send match count response
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('22141', '0722445566',
    'We have 32 ladies who match your choice! We will send you details of 3 of them shortly.',
    'MATCH_RESULT', 'OUTGOING');

-- Send individual match details
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('22141', '0722445566',
    'Lina Moraa aged 29, 0722010203. Dorine Gakii aged 26, 0701223344. Aisha Bahati aged 27, 0700112233. Send NEXT to 22141 to receive more.',
    'MATCH_RESULT', 'OUTGOING');


-- -----------------------------------------------
-- 6. NEXT (paginating through matches)
-- -----------------------------------------------
-- Log the NEXT request
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('0722445566', '22141', 'NEXT', 'NEXT', 'INCOMING');

-- Fetch next 3 matches (OFFSET increases by 3 each time)
SELECT name, age, phone_number
FROM users
WHERE gender = 'Female'
  AND age BETWEEN 26 AND 30
  AND town ILIKE 'Nairobi'
  AND phone_number != '0722445566'
ORDER BY created_at DESC
LIMIT 3 OFFSET 3;  -- increment OFFSET by 3 for each NEXT

-- Send next batch of matches
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('22141', '0722445566',
    'Pamela Nafula aged 26, 0722040506. Maria Mwende aged 28, 0702556677. Keziah Cheptab aged 28, 0708990011. Send NEXT for more.',
    'MATCH_RESULT', 'OUTGOING');


-- -----------------------------------------------
-- 7. MORE DETAILS (send a phone number to get full profile)
-- -----------------------------------------------
-- Log the details request
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('0722445566', '22141', '0702556677', 'MORE_DETAILS', 'INCOMING');

-- Query full profile of the requested user
SELECT name, age, county, town, level_of_education, profession, marital_status, religion, ethnicity
FROM users
WHERE phone_number = '0702556677';

-- Send full profile to requester
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('22141', '0722445566',
    'Maria Mwende aged 28, Nairobi County, Kasarani town, Graduate, Nurse, single, Christian, Kamba. Send DESCRIBE 0702556677 for more.',
    'MORE_DETAILS', 'OUTGOING');

-- Notify the requested person about the interest
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('22141', '0702556677',
    'Hi Maria, a man called Jamal is interested in you and requested your details. He is aged 29 based in Mombasa. Do you want to know more about him? Send YES to 22141',
    'INTEREST_NOTIFICATION', 'OUTGOING');


-- -----------------------------------------------
-- 8. DESCRIBE (get self-description of a user)
-- -----------------------------------------------
-- Log the describe request
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('0722445566', '22141', 'DESCRIBE 0702556677', 'DESCRIBE', 'INCOMING');

-- Query self-description
SELECT name, self_description
FROM users
WHERE phone_number = '0702556677';

-- Send self-description to requester
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('22141', '0722445566',
    'Maria describes herself as Diligent, loving, dedicated and will make you tick',
    'DESCRIBE', 'OUTGOING');


-- -----------------------------------------------
-- 9. CONFIRMATION (YES - requested person wants to know more)
-- -----------------------------------------------
-- Log the YES confirmation
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('0702556677', '22141', 'YES', 'CONFIRMATION', 'INCOMING');

-- Query the interested person's full profile (Jamal)
SELECT name, age, county, town, level_of_education, profession, marital_status, religion, ethnicity, phone_number
FROM users
WHERE phone_number = '0722445566';

-- Send Jamal's profile to Maria
INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
VALUES ('22141', '0702556677',
    'Jamal Jalang''o aged 29, Mombasa County, Bamburi town, Graduate, Accountant, divorced, Muslim, Somali. Send DESCRIBE 0722445566 for more.',
    'CONFIRMATION', 'OUTGOING');
