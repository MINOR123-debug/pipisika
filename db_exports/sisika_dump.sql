BEGIN TRANSACTION;
CREATE TABLE admins (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            role TEXT DEFAULT 'moderator',
            permissions TEXT DEFAULT 'basic',
            created_at TEXT,
            last_active TEXT,
            is_active BOOLEAN DEFAULT 1
        );
CREATE TABLE chats (
            chat_id INTEGER PRIMARY KEY,
            chat_title TEXT,
            created_at TEXT,
            last_active TEXT,
            total_games INTEGER DEFAULT 0,
            is_active BOOLEAN DEFAULT 1
        );
INSERT INTO "chats" VALUES(-4625399887,'Chat','2025-10-11T13:20:27.394573','2025-10-11T13:20:27.394573',1,1);
INSERT INTO "chats" VALUES(-946396920,'Chat','2025-10-11T13:22:08.882998','2025-10-11T13:22:08.882998',1,1);
CREATE TABLE daily_rewards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            reward_date TEXT,
            streak_count INTEGER DEFAULT 1,
            coins_rewarded INTEGER,
            size_bonus INTEGER,
            claimed_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users (user_id),
            UNIQUE(user_id, reward_date)
        );
CREATE TABLE partner_links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            partner_id INTEGER NOT NULL,
            link_code TEXT UNIQUE NOT NULL,
            campaign_name TEXT DEFAULT 'main',
            target_url TEXT,
            total_clicks INTEGER DEFAULT 0,
            total_conversions INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            is_active BOOLEAN DEFAULT 1,
            FOREIGN KEY (partner_id) REFERENCES partners (user_id)
        );
CREATE TABLE partner_payouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            partner_id INTEGER NOT NULL,
            amount_coins INTEGER NOT NULL,
            payout_type TEXT DEFAULT 'referral',
            description TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (partner_id) REFERENCES partners (user_id)
        );
CREATE TABLE partner_referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            partner_id INTEGER NOT NULL,
            referred_user_id INTEGER NOT NULL,
            partner_code TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            visit_count INTEGER DEFAULT 1,
            first_visit_at TEXT NOT NULL,
            last_visit_at TEXT,
            converted_at TEXT,
            conversion_type TEXT,
            conversion_value INTEGER DEFAULT 0,
            reward_coins INTEGER DEFAULT 0,
            rewarded_at TEXT,
            FOREIGN KEY (partner_id) REFERENCES partners (user_id),
            FOREIGN KEY (referred_user_id) REFERENCES users (user_id),
            UNIQUE(referred_user_id)
        );
CREATE TABLE partners (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            partner_code TEXT UNIQUE NOT NULL,
            is_active BOOLEAN DEFAULT 1,
            created_at TEXT NOT NULL,
            total_earned_coins INTEGER DEFAULT 0,
            total_referrals INTEGER DEFAULT 0,
            total_conversions INTEGER DEFAULT 0,
            last_activity TEXT,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
CREATE TABLE payment_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            subscription_type TEXT,
            amount REAL,
            currency TEXT DEFAULT 'EUR',
            status TEXT DEFAULT 'completed',
            created_at TEXT,
            stars_amount INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
CREATE TABLE promocodes (
            code TEXT PRIMARY KEY,
            bonus_size INTEGER,
            uses_left INTEGER,
            expires_at TEXT,
            created_by INTEGER,
            created_at TEXT,
            is_active BOOLEAN DEFAULT 1,
            promo_type TEXT DEFAULT 'size'  -- 'size', 'coins', 'subscription'
        );
CREATE TABLE referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            referrer_id INTEGER,
            referred_id INTEGER,
            status TEXT DEFAULT 'pending',  -- 'pending', 'completed', 'rewarded'
            reward_coins INTEGER DEFAULT 0,
            created_at TEXT,
            completed_at TEXT,
            FOREIGN KEY (referrer_id) REFERENCES users (user_id),
            FOREIGN KEY (referred_id) REFERENCES users (user_id),
            UNIQUE(referred_id)
        );
CREATE TABLE reward_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            reward_type TEXT,  -- 'game', 'daily_login', 'streak', 'referral', 'subscription'
            coins_earned INTEGER,
            size_increase INTEGER,
            created_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
CREATE TABLE stars_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            subscription_type TEXT,
            stars_amount INTEGER,
            bonus_coins INTEGER,
            status TEXT DEFAULT 'completed',
            created_at TEXT,
            transaction_id TEXT,
            receipt_sent BOOLEAN DEFAULT 0,
            invoice_payload TEXT,
            telegram_payment_charge_id TEXT,
            provider_payment_charge_id TEXT,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
CREATE TABLE subscription_announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            subscription_type TEXT,
            announcement_type TEXT,
            chat_id INTEGER,
            message_id INTEGER,
            created_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
CREATE TABLE subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            subscription_type TEXT,
            status TEXT DEFAULT 'active',
            starts_at TEXT,
            expires_at TEXT,
            created_at TEXT,
            updated_at TEXT,
            payment_method TEXT DEFAULT 'stars',
            transaction_id TEXT,
            stars_amount INTEGER DEFAULT 0,
            bonus_coins INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
CREATE TABLE user_bonuses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            bonus_type TEXT,  -- 'daily', 'referral', 'streak', 'promo', 'subscription'
            bonus_coins INTEGER,
            bonus_size INTEGER,
            description TEXT,
            created_at TEXT,
            expires_at TEXT,
            is_used BOOLEAN DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
CREATE TABLE user_sizes (
            user_id INTEGER,
            chat_id INTEGER,
            sisika_size INTEGER DEFAULT 0,
            last_play_date TEXT,
            daily_streak INTEGER DEFAULT 0,
            last_streak_date TEXT,
            premium_bonus_applied BOOLEAN DEFAULT 0,
            PRIMARY KEY (user_id, chat_id)
        );
INSERT INTO "user_sizes" VALUES(1332517469,-4625399887,6,'2025-10-11T13:20:27.392574',0,'2025-10-11T13:20:27.392574',0);
INSERT INTO "user_sizes" VALUES(1332517469,-946396920,7,'2025-10-11T13:22:08.880998',0,'2025-10-11T13:22:08.880998',0);
CREATE TABLE users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            created_at TEXT,
            total_coins INTEGER DEFAULT 0,
            total_games INTEGER DEFAULT 0,
            last_active TEXT,
            language_code TEXT DEFAULT 'uk',
            referral_code TEXT UNIQUE,
            referred_by INTEGER,
            total_referrals INTEGER DEFAULT 0
        );
INSERT INTO "users" VALUES(1332517469,'X1_Minor','『X1』 𝕄𝕚ℕ𝕆ℝ 乂','','2025-10-11T13:20:27.233574',2,2,'2025-10-11T13:22:08.882998','uk',NULL,NULL,0);
DELETE FROM "sqlite_sequence";
COMMIT;
