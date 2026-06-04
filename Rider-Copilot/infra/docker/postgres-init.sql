-- NowGo AI — PostgreSQL schema
-- README § 11.1 核心表设计 (all 4 tables)

-- ── 1. user_profile ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS user_profile (
    user_id          VARCHAR(64)  PRIMARY KEY,
    preference_tags  JSONB        NOT NULL DEFAULT '[]',
    avg_budget       INTEGER      NOT NULL DEFAULT 150,
    mobility_pref    VARCHAR(32)  NOT NULL DEFAULT 'walk',
    scene_pref       JSONB        NOT NULL DEFAULT '{}',
    food_preferences JSONB        NOT NULL DEFAULT '[]',
    vibe_counts      JSONB        NOT NULL DEFAULT '{}',
    recent_feedback  JSONB        NOT NULL DEFAULT '[]',   -- last 20 feedback events
    session_count    INTEGER      NOT NULL DEFAULT 0,
    avg_liked_budget INTEGER      NOT NULL DEFAULT 0,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_user_profile_updated ON user_profile (updated_at DESC);

-- ── 2. poi_info ───────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS poi_info (
    poi_id          VARCHAR(64)  PRIMARY KEY,
    name            VARCHAR(128) NOT NULL,
    category        VARCHAR(32)  NOT NULL,   -- dinner / walk / coffee
    lat             DOUBLE PRECISION,
    lng             DOUBLE PRECISION,
    area            VARCHAR(64),             -- 商圈/区域
    avg_price       INTEGER      NOT NULL DEFAULT 0,
    open_hours      JSONB        NOT NULL DEFAULT '{}',
    tags            JSONB        NOT NULL DEFAULT '[]',
    score_features  JSONB        NOT NULL DEFAULT '{}',
    vibe            VARCHAR(32),
    is_active       BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_poi_category  ON poi_info (category);
CREATE INDEX IF NOT EXISTS idx_poi_area      ON poi_info (area);
CREATE INDEX IF NOT EXISTS idx_poi_active    ON poi_info (is_active);

-- ── 3. route_task ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS route_task (
    task_id         VARCHAR(64)  PRIMARY KEY,
    user_id         VARCHAR(64)  NOT NULL,
    task_status     VARCHAR(32)  NOT NULL DEFAULT 'INIT',
                                          -- INIT / PLANNING / EXECUTING / REPLANNING / FINISHED
    request_json    JSONB        NOT NULL DEFAULT '{}',
    route_result    JSONB        NOT NULL DEFAULT '{}',
    total_duration  INTEGER,
    total_budget    INTEGER,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_route_task_user   ON route_task (user_id);
CREATE INDEX IF NOT EXISTS idx_route_task_status ON route_task (task_status);
CREATE INDEX IF NOT EXISTS idx_route_task_created ON route_task (created_at DESC);

-- ── 4. feedback_log ───────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS feedback_log (
    id              BIGSERIAL    PRIMARY KEY,
    task_id         VARCHAR(64)  NOT NULL,
    user_id         VARCHAR(64),
    poi_id          VARCHAR(64)  NOT NULL,
    poi_category    VARCHAR(32),           -- dinner / walk / coffee
    action          VARCHAR(32)  NOT NULL, -- like / skip / replace
    reason          VARCHAR(512),
    cost_estimate   INTEGER,
    session_id      VARCHAR(64),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_feedback_task   ON feedback_log (task_id);
CREATE INDEX IF NOT EXISTS idx_feedback_user   ON feedback_log (user_id);
CREATE INDEX IF NOT EXISTS idx_feedback_poi    ON feedback_log (poi_id);
CREATE INDEX IF NOT EXISTS idx_feedback_action ON feedback_log (action);
CREATE INDEX IF NOT EXISTS idx_feedback_created ON feedback_log (created_at DESC);

-- ── 5. conversation_history ───────────────────────────────────────────────────
-- (§ 8.4 短期会话记忆)
CREATE TABLE IF NOT EXISTS conversation_history (
    id              BIGSERIAL    PRIMARY KEY,
    session_id      VARCHAR(64)  NOT NULL,
    user_id         VARCHAR(64)  NOT NULL,
    role            VARCHAR(16)  NOT NULL, -- 'user' | 'assistant'
    content         TEXT         NOT NULL,
    task_id         VARCHAR(64),
    turn_index      INTEGER      NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_conv_session  ON conversation_history (session_id);
CREATE INDEX IF NOT EXISTS idx_conv_user     ON conversation_history (user_id);
CREATE INDEX IF NOT EXISTS idx_conv_created  ON conversation_history (created_at DESC);

-- ── Seed: 20 Beijing POIs (mirrors poi_store.py) ─────────────────────────────
INSERT INTO poi_info (poi_id, name, category, area, avg_price, vibe, tags, is_active) VALUES
  ('r001', '云海肴·云南菜',   'dinner', '国贸',   88,  '轻松', '["云南菜","花草茶","网红"]', TRUE),
  ('r002', '绿茶餐厅',        'dinner', '三里屯',  78,  '轻松', '["江南菜","性价比","聚餐"]', TRUE),
  ('r003', '四季民福·烤鸭',   'dinner', '王府井', 148,  '正式', '["北京烤鸭","老字号"]',      TRUE),
  ('r004', '海底捞（国贸）',  'dinner', '国贸',   120,  '热闹', '["火锅","服务好"]',           TRUE),
  ('r005', '胡大饭馆·小龙虾', 'dinner', '簋街',    85,  '热闹', '["小龙虾","夜宵","簋街"]',   TRUE),
  ('r006', '京兆尹·素食',     'dinner', '雍和宫', 158,  '安静', '["素食","庭院","高端"]',     TRUE),
  ('r007', 'Da Dong·烤鸭',   'dinner', '东直门', 168,  '正式', '["北京烤鸭","创意"]',         TRUE),
  ('r008', '麻小·小龙虾',     'dinner', '簋街',    75,  '热闹', '["小龙虾","性价比"]',         TRUE),
  ('r011', '国贸商圈步行街',  'walk',   '国贸',     0,  '轻松', '["购物","步行街","室外"]',   TRUE),
  ('r012', '三里屯酒吧街',    'walk',   '三里屯',   0,  '热闹', '["夜生活","潮流","室外"]',   TRUE),
  ('r013', '南锣鼓巷',        'walk',   '东城',     0,  '文艺', '["胡同","历史","文创"]',     TRUE),
  ('r014', '日坛公园步道',    'walk',   '朝阳',     0,  '安静', '["公园","跑步","室外"]',     TRUE),
  ('r015', '护城河绿道',      'walk',   '西城',     0,  '安静', '["绿道","骑行","室外"]',     TRUE),
  ('r016', '798艺术区',       'walk',   '798',      0,  '文艺', '["艺术","展览","拍照"]',     TRUE),
  ('r017', '后海滨水步道',    'walk',   '西城',     0,  '轻松', '["湖景","酒吧","夜景"]',     TRUE),
  ('r021', 'M Stand（国贸）', 'coffee', '国贸',    52,  '轻松', '["精品咖啡","拍照","网红"]', TRUE),
  ('r022', 'Seesaw Coffee',  'coffee', '三里屯',  45,  '安静', '["精品咖啡","工作","独处"]', TRUE),
  ('r023', 'Manner Coffee',  'coffee', '国贸',    32,  '轻松', '["快取","性价比","外带"]',   TRUE),
  ('r024', 'Fisheye Coffee', 'coffee', '798',     58,  '文艺', '["精品咖啡","单品","展览"]', TRUE),
  ('r025', '隅田川咖啡',     'coffee', '王府井',  38,  '轻松', '["日式","连锁","便捷"]',     TRUE),
  ('r026', 'POKE BOWL+咖啡', 'coffee', '三里屯',  68,  '文艺', '["精品咖啡","健康","轻食"]', TRUE)
ON CONFLICT (poi_id) DO NOTHING;
