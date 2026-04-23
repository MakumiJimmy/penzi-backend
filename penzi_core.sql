-- =============================================
-- PENZI DATING SERVICE - CORE SCHEMA
-- Only includes required tables: users and messages
-- =============================================

-- 1) USERS TABLE
CREATE TABLE IF NOT EXISTS users (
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
CREATE TABLE IF NOT EXISTS messages (
    id              SERIAL PRIMARY KEY,
    sender_phone    VARCHAR(15) NOT NULL,
    receiver_phone  VARCHAR(15) NOT NULL,
    message_content TEXT NOT NULL,
    message_type    VARCHAR(30) NOT NULL,
    direction       VARCHAR(10) NOT NULL CHECK (direction IN ('INCOMING', 'OUTGOING')),
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Core Indexes
CREATE INDEX IF NOT EXISTS idx_users_phone ON users(phone_number);
CREATE INDEX IF NOT EXISTS idx_messages_phones ON messages(sender_phone, receiver_phone);

-- =============================================
-- ESSENTIAL QUERIES
-- =============================================

-- 1. REGISTRATION: Create initial profile
-- INSERT INTO users (phone_number, name, age, gender, county, town)
-- VALUES ('0722445566', 'Jamal', 29, 'Male', 'Mombasa', 'Bamburi');

-- 2. REGISTRATION: Update with more details
-- UPDATE users 
-- SET level_of_education = 'graduate', profession = 'accountant', marital_status = 'divorced'
-- WHERE phone_number = '0722445566';

-- 3. REGISTRATION: Add self-description
-- UPDATE users SET self_description = 'tall, dark and handsome' WHERE phone_number = '0722445566';

-- 4. LOGGING: Save an incoming or outgoing SMS
-- INSERT INTO messages (sender_phone, receiver_phone, message_content, message_type, direction)
-- VALUES ('0722445566', '22141', 'match#26-30#Nairobi', 'MATCH_REQUEST', 'INCOMING');

-- 5. MATCHING: Find users of opposite gender in a specific age range and town
-- SELECT name, age, phone_number 
-- FROM users 
-- WHERE gender = 'Female' 
--   AND age BETWEEN 26 AND 30 
--   AND town ILIKE 'Nairobi'
--   AND phone_number != '0722445566' -- Don't match with self
-- ORDER BY created_at DESC
-- LIMIT 3 OFFSET 0;

-- 6. HISTORY: View message logs for a specific user
-- SELECT sender_phone, receiver_phone, message_content, created_at 
-- FROM messages 
-- WHERE sender_phone = '0722445566' OR receiver_phone = '0722445566'
-- ORDER BY created_at DESC;

-- 7. ADMIN: Get summary statistics (Total Users, Total Messages)
-- SELECT (SELECT COUNT(*) FROM users) as total_users, (SELECT COUNT(*) FROM messages) as total_messages;
