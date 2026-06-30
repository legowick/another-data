-- 在已有 movie_industry_db 上补齐登录与评论评分相关表（不删库、不丢数据）
-- 若库是旧版脚本建的且缺少 accounts，执行本文件即可。
-- 用法：mysql -u root -p movie_industry_db < sql/03_auth_tables_migration.sql

USE movie_industry_db;

CREATE TABLE IF NOT EXISTS accounts (
    account_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '账户主键',
    username VARCHAR(64) NOT NULL COMMENT '登录账号',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希',
    role ENUM('admin', 'user') NOT NULL COMMENT '角色',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '注册时间',
    PRIMARY KEY (account_id),
    UNIQUE KEY uk_accounts_username (username)
) ENGINE=InnoDB COMMENT='系统账户表';

CREATE TABLE IF NOT EXISTS movie_ratings (
    rating_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '评分主键',
    movie_id BIGINT UNSIGNED NOT NULL COMMENT '电影外键',
    account_id BIGINT UNSIGNED NOT NULL COMMENT '账户外键',
    score DECIMAL(2, 1) NOT NULL COMMENT '评分 0-5',
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (rating_id),
    UNIQUE KEY uk_rating_movie_account (movie_id, account_id),
    KEY idx_movie_ratings_movie (movie_id),
    KEY idx_movie_ratings_account (account_id),
    CONSTRAINT chk_movie_rating_score
        CHECK (score >= 0 AND score <= 5),
    CONSTRAINT fk_movie_ratings_movie
        FOREIGN KEY (movie_id)
        REFERENCES movies (movie_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_movie_ratings_account
        FOREIGN KEY (account_id)
        REFERENCES accounts (account_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='电影评分表';

CREATE TABLE IF NOT EXISTS movie_reviews (
    review_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '评论主键',
    movie_id BIGINT UNSIGNED NOT NULL COMMENT '电影外键',
    account_id BIGINT UNSIGNED NOT NULL COMMENT '账户外键',
    content TEXT NOT NULL COMMENT '评论内容',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '发表时间',
    PRIMARY KEY (review_id),
    UNIQUE KEY uk_review_movie_account (movie_id, account_id),
    KEY idx_movie_reviews_movie_created (movie_id, created_at),
    CONSTRAINT fk_movie_reviews_movie
        FOREIGN KEY (movie_id)
        REFERENCES movies (movie_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_movie_reviews_account
        FOREIGN KEY (account_id)
        REFERENCES accounts (account_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE
) ENGINE=InnoDB COMMENT='电影评论表';

ALTER TABLE roles
    DROP INDEX uk_role_movie_actor_name;

-- 默认管理员 admin / admin123（与 02_seed.sql 一致；已存在则忽略）
INSERT IGNORE INTO accounts (username, password_hash, role) VALUES (
    'admin',
    'scrypt:32768:8:1$kTSul3SGMI1zQm0B$dcec3e0edb741bc208c15713014944a9fe35fe223722e3c1c135672a413e03456967f10c61d92e4b881771963515ea1e83b55856b62800effe04fd02a9ea0d5d',
    'admin'
);
