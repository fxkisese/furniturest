-- Migration: 003_create_ai_pipeline.sql
-- Description: product_images, ai_analyses, ai_predictions, ai_confidence_scores, admin_corrections, training_dataset

CREATE TABLE product_images (
    id              UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id      UUID            NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    storage_key     TEXT            NOT NULL UNIQUE,
    cdn_url         TEXT            NOT NULL,
    thumbnail_url   TEXT,
    role            VARCHAR(30)     NOT NULL DEFAULT 'GALLERY'
                        CHECK (role IN ('PRIMARY','GALLERY','LIFESTYLE','DIMENSION_DIAGRAM','DETAIL')),
    width_px        INTEGER,
    height_px       INTEGER,
    file_size_bytes INTEGER,
    mime_type       VARCHAR(50)     NOT NULL DEFAULT 'image/webp',
    sort_order      INTEGER         NOT NULL DEFAULT 0,
    alt_text        VARCHAR(255),
    enhancements    TEXT[],
    is_processed    BOOLEAN         NOT NULL DEFAULT FALSE,
    uploaded_by     UUID            REFERENCES users(id) ON DELETE SET NULL,
    uploaded_at     TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_pi_product     ON product_images(product_id);
CREATE INDEX idx_pi_role        ON product_images(product_id, role);
CREATE INDEX idx_pi_unprocessed ON product_images(id) WHERE is_processed = FALSE;

CREATE TABLE ai_analyses (
    id                  UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    product_image_id    UUID            NOT NULL REFERENCES product_images(id) ON DELETE CASCADE,
    product_id          UUID            NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    model_name          VARCHAR(100)    NOT NULL,
    model_version       VARCHAR(50)     NOT NULL,
    pipeline_version    VARCHAR(20)     NOT NULL,
    status              VARCHAR(20)     NOT NULL DEFAULT 'PENDING'
                            CHECK (status IN ('PENDING','PROCESSING','COMPLETED','FAILED')),
    raw_output          JSONB,
    processing_time_ms  INTEGER,
    error_message       TEXT,
    analysed_at         TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_aa_product  ON ai_analyses(product_id);
CREATE INDEX idx_aa_image    ON ai_analyses(product_image_id);
CREATE INDEX idx_aa_status   ON ai_analyses(status);

CREATE TABLE ai_predictions (
    id                          UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    ai_analysis_id              UUID        NOT NULL REFERENCES ai_analyses(id) ON DELETE CASCADE,
    product_id                  UUID        NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    predicted_category_id       INTEGER     REFERENCES categories(id) ON DELETE SET NULL,
    predicted_subcategory_id    INTEGER     REFERENCES subcategories(id) ON DELETE SET NULL,
    predicted_brand_id          INTEGER     REFERENCES brands(id) ON DELETE SET NULL,
    predicted_style_id          INTEGER     REFERENCES styles(id) ON DELETE SET NULL,
    generated_name              TEXT,
    generated_description       TEXT,
    generated_seo_title         VARCHAR(70),
    generated_seo_desc          VARCHAR(160),
    generated_keywords          TEXT[],
    extracted_colours           JSONB,
    extracted_materials         JSONB,
    extracted_dimensions        JSONB,
    extracted_attributes        JSONB,
    overall_confidence          NUMERIC(5,4),
    confidence_grade            CHAR(1)     CHECK (confidence_grade IN ('A','B','C','F')),
    pipeline_action             VARCHAR(15) CHECK (pipeline_action IN ('AUTO_APPROVE','ADMIN_REVIEW','REJECT')),
    is_approved                 BOOLEAN     NOT NULL DEFAULT FALSE,
    approved_by                 UUID        REFERENCES users(id) ON DELETE SET NULL,
    approved_at                 TIMESTAMPTZ,
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_ap_product  ON ai_predictions(product_id);
CREATE INDEX idx_ap_analysis ON ai_predictions(ai_analysis_id);
CREATE INDEX idx_ap_approved ON ai_predictions(is_approved);

CREATE TABLE ai_confidence_scores (
    id                  BIGSERIAL       PRIMARY KEY,
    ai_prediction_id    UUID            NOT NULL REFERENCES ai_predictions(id) ON DELETE CASCADE,
    attribute_name      VARCHAR(100)    NOT NULL,
    predicted_value     TEXT            NOT NULL,
    confidence_score    NUMERIC(5,4)    NOT NULL CHECK (confidence_score BETWEEN 0 AND 1),
    detection_method    VARCHAR(30),
    is_fallback         BOOLEAN         NOT NULL DEFAULT FALSE,
    requires_review     BOOLEAN         NOT NULL DEFAULT FALSE,
    alternatives        JSONB,
    is_correct          BOOLEAN,
    reviewed_at         TIMESTAMPTZ
);
CREATE INDEX idx_acs_prediction ON ai_confidence_scores(ai_prediction_id);
CREATE INDEX idx_acs_attribute  ON ai_confidence_scores(attribute_name);
CREATE INDEX idx_acs_low        ON ai_confidence_scores(confidence_score)
    WHERE confidence_score < 0.75 AND is_correct IS NULL;

CREATE TABLE admin_corrections (
    id                      UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id              UUID            NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    ai_prediction_id        UUID            REFERENCES ai_predictions(id) ON DELETE SET NULL,
    corrected_by            UUID            NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    field_name              VARCHAR(100)    NOT NULL,
    old_value               TEXT,
    new_value               TEXT,
    correction_notes        TEXT,
    is_exported_to_training BOOLEAN         NOT NULL DEFAULT FALSE,
    corrected_at            TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_ac_product      ON admin_corrections(product_id);
CREATE INDEX idx_ac_not_exported ON admin_corrections(id) WHERE is_exported_to_training = FALSE;

CREATE TABLE training_dataset (
    id                  UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    product_image_id    UUID            NOT NULL REFERENCES product_images(id) ON DELETE CASCADE,
    label_source        VARCHAR(30)     NOT NULL CHECK (label_source IN ('AI_APPROVED','ADMIN_CORRECTED','MANUAL')),
    labels              JSONB           NOT NULL,
    split               VARCHAR(10)     NOT NULL DEFAULT 'TRAIN' CHECK (split IN ('TRAIN','VALIDATION','TEST')),
    model_version_used  VARCHAR(50),
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_td_split  ON training_dataset(split);
CREATE INDEX idx_td_source ON training_dataset(label_source);
