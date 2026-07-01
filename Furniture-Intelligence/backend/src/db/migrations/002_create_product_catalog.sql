-- Migration: 002_create_product_catalog.sql
-- Description: Categories, subcategories, brands, materials, colours, styles, products, junctions

-- ─── Categories ─────────────────────────────────────────────────────────────
CREATE TABLE categories (
    id          SERIAL          PRIMARY KEY,
    name        VARCHAR(150)    NOT NULL UNIQUE,
    slug        VARCHAR(150)    NOT NULL UNIQUE,
    description TEXT,
    image_url   TEXT,
    is_active   BOOLEAN         NOT NULL DEFAULT TRUE,
    sort_order  INTEGER         NOT NULL DEFAULT 0,
    created_at  TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_categories_slug      ON categories(slug);
CREATE INDEX idx_categories_is_active ON categories(is_active);

-- ─── Subcategories ───────────────────────────────────────────────────────────
CREATE TABLE subcategories (
    id              SERIAL          PRIMARY KEY,
    category_id     INTEGER         NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
    name            VARCHAR(150)    NOT NULL,
    slug            VARCHAR(150)    NOT NULL UNIQUE,
    description     TEXT,
    is_active       BOOLEAN         NOT NULL DEFAULT TRUE,
    sort_order      INTEGER         NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    UNIQUE (category_id, name)
);
CREATE INDEX idx_subcategories_category ON subcategories(category_id);
CREATE INDEX idx_subcategories_slug     ON subcategories(slug);

-- ─── Brands ─────────────────────────────────────────────────────────────────
CREATE TABLE brands (
    id                  SERIAL          PRIMARY KEY,
    name                VARCHAR(200)    NOT NULL UNIQUE,
    slug                VARCHAR(200)    NOT NULL UNIQUE,
    logo_url            TEXT,
    website_url         TEXT,
    country_of_origin   VARCHAR(100),
    is_active           BOOLEAN         NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_brands_slug ON brands(slug);

-- ─── Suppliers ──────────────────────────────────────────────────────────────
CREATE TABLE suppliers (
    id              SERIAL          PRIMARY KEY,
    name            VARCHAR(255)    NOT NULL UNIQUE,
    contact_name    VARCHAR(255),
    email           VARCHAR(255),
    phone           VARCHAR(30),
    address         TEXT,
    country         VARCHAR(100),
    is_active       BOOLEAN         NOT NULL DEFAULT TRUE,
    lead_time_days  INTEGER,
    payment_terms   VARCHAR(100),
    notes           TEXT,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

-- ─── Materials ──────────────────────────────────────────────────────────────
CREATE TABLE materials (
    id          SERIAL          PRIMARY KEY,
    name        VARCHAR(100)    NOT NULL UNIQUE,
    slug        VARCHAR(100)    NOT NULL UNIQUE,
    description TEXT
);

-- ─── Colours ────────────────────────────────────────────────────────────────
CREATE TABLE colours (
    id          SERIAL          PRIMARY KEY,
    name        VARCHAR(100)    NOT NULL UNIQUE,
    hex_code    CHAR(7)         NOT NULL UNIQUE,
    slug        VARCHAR(100)    NOT NULL UNIQUE,
    family      VARCHAR(50)
);
CREATE INDEX idx_colours_family ON colours(family);

-- ─── Styles ─────────────────────────────────────────────────────────────────
CREATE TABLE styles (
    id          SERIAL          PRIMARY KEY,
    name        VARCHAR(100)    NOT NULL UNIQUE,
    slug        VARCHAR(100)    NOT NULL UNIQUE,
    description TEXT
);

-- ─── Products ───────────────────────────────────────────────────────────────
CREATE TABLE products (
    id                  UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    sku                 VARCHAR(100)    NOT NULL UNIQUE,
    product_name        VARCHAR(500)    NOT NULL,
    slug                VARCHAR(500)    NOT NULL UNIQUE,
    subcategory_id      INTEGER         NOT NULL REFERENCES subcategories(id) ON DELETE RESTRICT,
    brand_id            INTEGER         REFERENCES brands(id) ON DELETE SET NULL,
    supplier_id         INTEGER         REFERENCES suppliers(id) ON DELETE SET NULL,
    base_price          NUMERIC(12,2)   CHECK (base_price >= 0),
    sale_price          NUMERIC(12,2)   CHECK (sale_price >= 0),
    cost_price          NUMERIC(12,2)   CHECK (cost_price >= 0),
    currency            CHAR(3)         NOT NULL DEFAULT 'GBP',
    short_description   TEXT,
    long_description    TEXT,
    weight_kg           NUMERIC(8,2),
    length_cm           NUMERIC(8,2),
    width_cm            NUMERIC(8,2),
    height_cm           NUMERIC(8,2),
    shape               VARCHAR(30),
    finish              VARCHAR(50),
    leg_type            VARCHAR(50),
    room                VARCHAR(50),
    indoor_outdoor      VARCHAR(20)     DEFAULT 'Indoor',
    use_case            VARCHAR(30)     DEFAULT 'Home',
    assembly_required   VARCHAR(15)     DEFAULT 'Unknown',
    seating_capacity    INTEGER,
    drawer_count        INTEGER         NOT NULL DEFAULT 0,
    door_count          INTEGER         NOT NULL DEFAULT 0,
    shelf_count         INTEGER         NOT NULL DEFAULT 0,
    status              VARCHAR(30)     NOT NULL DEFAULT 'DRAFT'
                            CHECK (status IN ('DRAFT','AWAITING_UPLOAD','PROCESSING','PENDING_REVIEW','APPROVED','ACTIVE','ARCHIVED','DISCONTINUED','REJECTED','REQUIRES_REUPLOAD')),
    is_featured         BOOLEAN         NOT NULL DEFAULT FALSE,
    ai_processed        BOOLEAN         NOT NULL DEFAULT FALSE,
    ai_confidence_avg   NUMERIC(5,4),
    created_by          UUID            REFERENCES users(id) ON DELETE SET NULL,
    approved_by         UUID            REFERENCES users(id) ON DELETE SET NULL,
    launched_at         DATE,
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_products_sku         ON products(sku);
CREATE INDEX idx_products_slug        ON products(slug);
CREATE INDEX idx_products_subcategory ON products(subcategory_id);
CREATE INDEX idx_products_brand       ON products(brand_id);
CREATE INDEX idx_products_status      ON products(status);
CREATE INDEX idx_products_featured    ON products(is_featured);
CREATE INDEX idx_products_fts         ON products USING GIN(to_tsvector('english', product_name || ' ' || COALESCE(short_description, '')));

-- ─── Junction Tables ─────────────────────────────────────────────────────────
CREATE TABLE product_materials (
    product_id  UUID    NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    material_id INTEGER NOT NULL REFERENCES materials(id) ON DELETE RESTRICT,
    is_primary  BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (product_id, material_id)
);
CREATE INDEX idx_pm_material ON product_materials(material_id);

CREATE TABLE product_colours (
    product_id  UUID    NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    colour_id   INTEGER NOT NULL REFERENCES colours(id) ON DELETE RESTRICT,
    is_primary  BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (product_id, colour_id)
);
CREATE INDEX idx_pc_colour ON product_colours(colour_id);

CREATE TABLE product_styles (
    product_id UUID    NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    style_id   INTEGER NOT NULL REFERENCES styles(id) ON DELETE RESTRICT,
    PRIMARY KEY (product_id, style_id)
);
CREATE INDEX idx_ps_style ON product_styles(style_id);

CREATE TABLE supplier_products (
    id                  SERIAL          PRIMARY KEY,
    supplier_id         INTEGER         NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
    product_id          UUID            NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    supplier_sku        VARCHAR(100),
    unit_cost           NUMERIC(12,2)   NOT NULL CHECK (unit_cost >= 0),
    minimum_order_qty   INTEGER         NOT NULL DEFAULT 1,
    is_preferred        BOOLEAN         NOT NULL DEFAULT FALSE,
    UNIQUE (supplier_id, product_id)
);
CREATE INDEX idx_sp_product ON supplier_products(product_id);
