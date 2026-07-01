-- Migration: 001_create_users_and_rbac.sql
-- Description: Create users, roles, permissions, and junction tables

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ─── Roles ─────────────────────────────────────────────────────────────────
CREATE TABLE roles (
    id          SERIAL          PRIMARY KEY,
    name        VARCHAR(100)    NOT NULL UNIQUE,
    description TEXT,
    created_at  TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

-- ─── Permissions ────────────────────────────────────────────────────────────
CREATE TABLE permissions (
    id          SERIAL          PRIMARY KEY,
    name        VARCHAR(150)    NOT NULL UNIQUE,
    description TEXT,
    created_at  TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

-- ─── Users ─────────────────────────────────────────────────────────────────
CREATE TABLE users (
    id              UUID            PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(255)    NOT NULL UNIQUE,
    password_hash   VARCHAR(255)    NOT NULL,
    full_name       VARCHAR(255)    NOT NULL,
    phone           VARCHAR(30),
    avatar_url      TEXT,
    is_active       BOOLEAN         NOT NULL DEFAULT TRUE,
    is_verified     BOOLEAN         NOT NULL DEFAULT FALSE,
    last_login_at   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_users_email     ON users(email);
CREATE INDEX idx_users_is_active ON users(is_active);

-- ─── Role ↔ Permissions ────────────────────────────────────────────────────
CREATE TABLE role_permissions (
    role_id       INTEGER NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission_id INTEGER NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
    PRIMARY KEY (role_id, permission_id)
);

CREATE INDEX idx_role_permissions_role ON role_permissions(role_id);

-- ─── User ↔ Roles ──────────────────────────────────────────────────────────
CREATE TABLE user_roles (
    user_id    UUID        NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id    INTEGER     NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    granted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    granted_by UUID        REFERENCES users(id),
    PRIMARY KEY (user_id, role_id)
);

CREATE INDEX idx_user_roles_user ON user_roles(user_id);

-- ─── Seed: Default Roles ────────────────────────────────────────────────────
INSERT INTO roles (name, description) VALUES
  ('SUPER_ADMIN',       'Full system access'),
  ('CATALOG_MANAGER',   'Manage product catalog and AI review'),
  ('WAREHOUSE_STAFF',   'Manage inventory and warehouse'),
  ('ANALYST',           'Read-only analytics access'),
  ('CUSTOMER',          'Standard customer account');

-- ─── Seed: Default Permissions ──────────────────────────────────────────────
INSERT INTO permissions (name) VALUES
  ('product:create'), ('product:read'), ('product:update'),
  ('product:delete'), ('product:approve'), ('product:review'),
  ('inventory:read'), ('inventory:update'),
  ('order:create'), ('order:read'), ('order:update'),
  ('analytics:read'),
  ('ai:reanalyse'),
  ('user:manage');
