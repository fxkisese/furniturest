-- Migration: 004_create_orders_inventory_seo_analytics.sql

-- ─── Customers ──────────────────────────────────────────────────────────────
CREATE TABLE customers (
    id              UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID            UNIQUE REFERENCES users(id) ON DELETE SET NULL,
    email           VARCHAR(255)    NOT NULL,
    full_name       VARCHAR(255)    NOT NULL,
    phone           VARCHAR(30),
    default_address JSONB,
    total_orders    INTEGER         NOT NULL DEFAULT 0,
    total_spent     NUMERIC(14,2)   NOT NULL DEFAULT 0.00,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_customers_user  ON customers(user_id);
CREATE INDEX idx_customers_email ON customers(email);

-- ─── Warehouses ─────────────────────────────────────────────────────────────
CREATE TABLE warehouses (
    id          SERIAL          PRIMARY KEY,
    name        VARCHAR(255)    NOT NULL UNIQUE,
    code        VARCHAR(20)     NOT NULL UNIQUE,
    address     TEXT            NOT NULL,
    city        VARCHAR(100),
    country     VARCHAR(100),
    is_active   BOOLEAN         NOT NULL DEFAULT TRUE,
    capacity    INTEGER,
    manager_id  UUID            REFERENCES users(id) ON DELETE SET NULL,
    created_at  TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

-- ─── Inventory ──────────────────────────────────────────────────────────────
CREATE TABLE inventory (
    id                  BIGSERIAL       PRIMARY KEY,
    product_id          UUID            NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    warehouse_id        INTEGER         NOT NULL REFERENCES warehouses(id) ON DELETE RESTRICT,
    quantity_on_hand    INTEGER         NOT NULL DEFAULT 0 CHECK (quantity_on_hand >= 0),
    quantity_reserved   INTEGER         NOT NULL DEFAULT 0 CHECK (quantity_reserved >= 0),
    quantity_available  INTEGER         GENERATED ALWAYS AS (quantity_on_hand - quantity_reserved) STORED,
    reorder_point       INTEGER         NOT NULL DEFAULT 10,
    reorder_quantity    INTEGER         NOT NULL DEFAULT 50,
    last_restock_at     TIMESTAMPTZ,
    updated_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    UNIQUE (product_id, warehouse_id)
);
CREATE INDEX idx_inv_product   ON inventory(product_id);
CREATE INDEX idx_inv_warehouse ON inventory(warehouse_id);
CREATE INDEX idx_inv_low_stock ON inventory(product_id) WHERE quantity_available <= reorder_point;

-- ─── Orders ─────────────────────────────────────────────────────────────────
CREATE TABLE orders (
    id                  UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id         UUID            NOT NULL REFERENCES customers(id) ON DELETE RESTRICT,
    status              VARCHAR(30)     NOT NULL DEFAULT 'PENDING'
                            CHECK (status IN ('PENDING','CONFIRMED','PROCESSING','SHIPPED','DELIVERED','CANCELLED','REFUNDED')),
    shipping_address    JSONB           NOT NULL,
    billing_address     JSONB           NOT NULL,
    subtotal            NUMERIC(14,2)   NOT NULL,
    discount_amount     NUMERIC(14,2)   NOT NULL DEFAULT 0.00,
    tax_amount          NUMERIC(14,2)   NOT NULL DEFAULT 0.00,
    shipping_cost       NUMERIC(14,2)   NOT NULL DEFAULT 0.00,
    total_amount        NUMERIC(14,2)   NOT NULL,
    currency            CHAR(3)         NOT NULL DEFAULT 'GBP',
    shipping_carrier    VARCHAR(100),
    tracking_number     VARCHAR(255),
    notes               TEXT,
    placed_at           TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    shipped_at          TIMESTAMPTZ,
    delivered_at        TIMESTAMPTZ,
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_orders_customer  ON orders(customer_id);
CREATE INDEX idx_orders_status    ON orders(status);
CREATE INDEX idx_orders_placed_at ON orders(placed_at DESC);

CREATE TABLE order_items (
    id           UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id     UUID            NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id   UUID            NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    quantity     INTEGER         NOT NULL CHECK (quantity > 0),
    unit_price   NUMERIC(12,2)   NOT NULL,
    discount     NUMERIC(12,2)   NOT NULL DEFAULT 0.00,
    line_total   NUMERIC(14,2)   NOT NULL,
    warehouse_id INTEGER         REFERENCES warehouses(id)
);
CREATE INDEX idx_oi_order   ON order_items(order_id);
CREATE INDEX idx_oi_product ON order_items(product_id);

-- ─── SEO Data ────────────────────────────────────────────────────────────────
CREATE TABLE seo_data (
    id                  BIGSERIAL       PRIMARY KEY,
    product_id          UUID            NOT NULL UNIQUE REFERENCES products(id) ON DELETE CASCADE,
    meta_title          VARCHAR(70),
    meta_description    VARCHAR(160),
    og_title            VARCHAR(90),
    og_description      VARCHAR(200),
    og_image_url        TEXT,
    canonical_url       TEXT,
    schema_markup       JSONB,
    focus_keyword       VARCHAR(150),
    keywords            TEXT[],
    is_ai_generated     BOOLEAN         NOT NULL DEFAULT FALSE,
    last_generated_at   TIMESTAMPTZ,
    updated_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_seo_product ON seo_data(product_id);

-- ─── Analytics Events (Partitioned) ─────────────────────────────────────────
CREATE TABLE analytics_events (
    id          BIGSERIAL       NOT NULL,
    session_id  UUID            NOT NULL,
    user_id     UUID            REFERENCES users(id) ON DELETE SET NULL,
    event_type  VARCHAR(50)     NOT NULL,
    entity_type VARCHAR(30),
    entity_id   TEXT,
    metadata    JSONB,
    user_agent  TEXT,
    ip_address  INET,
    referrer    TEXT,
    created_at  TIMESTAMPTZ     NOT NULL DEFAULT NOW()
) PARTITION BY RANGE (created_at);

CREATE TABLE analytics_events_2026_06 PARTITION OF analytics_events
    FOR VALUES FROM ('2026-06-01') TO ('2026-07-01');
CREATE TABLE analytics_events_2026_07 PARTITION OF analytics_events
    FOR VALUES FROM ('2026-07-01') TO ('2026-08-01');
CREATE TABLE analytics_events_2026_08 PARTITION OF analytics_events
    FOR VALUES FROM ('2026-08-01') TO ('2026-09-01');

CREATE INDEX idx_ae_session    ON analytics_events(session_id);
CREATE INDEX idx_ae_user       ON analytics_events(user_id);
CREATE INDEX idx_ae_event_type ON analytics_events(event_type);
CREATE INDEX idx_ae_entity     ON analytics_events(entity_type, entity_id);

-- ─── Sales Summary (Aggregated) ──────────────────────────────────────────────
CREATE TABLE sales_summary (
    id              BIGSERIAL       PRIMARY KEY,
    summary_date    DATE            NOT NULL,
    period_type     VARCHAR(10)     NOT NULL CHECK (period_type IN ('DAILY','WEEKLY','MONTHLY')),
    product_id      UUID            REFERENCES products(id) ON DELETE SET NULL,
    category_id     INTEGER         REFERENCES categories(id) ON DELETE SET NULL,
    units_sold      INTEGER         NOT NULL DEFAULT 0,
    revenue         NUMERIC(16,2)   NOT NULL DEFAULT 0.00,
    orders_count    INTEGER         NOT NULL DEFAULT 0,
    UNIQUE (summary_date, period_type, product_id)
);
CREATE INDEX idx_ss_date    ON sales_summary(summary_date DESC);
CREATE INDEX idx_ss_product ON sales_summary(product_id);

-- ─── Recommendations ─────────────────────────────────────────────────────────
CREATE TABLE recommendations (
    id                      BIGSERIAL   PRIMARY KEY,
    source_product_id       UUID        NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    recommended_product_id  UUID        NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    score                   NUMERIC(6,5) NOT NULL CHECK (score BETWEEN 0 AND 1),
    strategy                VARCHAR(30) NOT NULL CHECK (strategy IN ('VISUAL_SIMILARITY','STYLE_MATCH','FREQUENTLY_BOUGHT_TOGETHER','PRICE_RANGE')),
    generated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (source_product_id, recommended_product_id, strategy),
    CHECK (source_product_id <> recommended_product_id)
);
CREATE INDEX idx_rec_source ON recommendations(source_product_id, strategy, score DESC);

-- ─── Notifications ────────────────────────────────────────────────────────────
CREATE TABLE notifications (
    id          UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID            NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type        VARCHAR(50)     NOT NULL,
    title       VARCHAR(255)    NOT NULL,
    body        TEXT,
    action_url  TEXT,
    is_read     BOOLEAN         NOT NULL DEFAULT FALSE,
    read_at     TIMESTAMPTZ,
    metadata    JSONB,
    created_at  TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_notif_user ON notifications(user_id, is_read, created_at DESC);

-- ─── Audit Logs (Partitioned) ─────────────────────────────────────────────────
CREATE TABLE audit_logs (
    id              BIGSERIAL   NOT NULL,
    user_id         UUID        REFERENCES users(id) ON DELETE SET NULL,
    action          VARCHAR(50) NOT NULL,
    resource_type   VARCHAR(100) NOT NULL,
    resource_id     TEXT        NOT NULL,
    old_data        JSONB,
    new_data        JSONB,
    ip_address      INET,
    user_agent      TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
) PARTITION BY RANGE (created_at);

CREATE TABLE audit_logs_2026_q2 PARTITION OF audit_logs
    FOR VALUES FROM ('2026-04-01') TO ('2026-07-01');
CREATE TABLE audit_logs_2026_q3 PARTITION OF audit_logs
    FOR VALUES FROM ('2026-07-01') TO ('2026-10-01');

CREATE INDEX idx_al_user     ON audit_logs(user_id);
CREATE INDEX idx_al_resource ON audit_logs(resource_type, resource_id);
CREATE INDEX idx_al_created  ON audit_logs(created_at DESC);
