SET NAMES utf8mb4;

-- Use a widely supported collation so the script works on MySQL 5.7+.
DROP DATABASE IF EXISTS movie_industry_db;
CREATE DATABASE movie_industry_db
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_general_ci;

USE movie_industry_db;

CREATE TABLE production_companies (
    company_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '公司主键',
    company_code VARCHAR(20) NOT NULL COMMENT '公司业务编号',
    name VARCHAR(100) NOT NULL COMMENT '公司名称',
    city VARCHAR(100) NOT NULL COMMENT '所在城市',
    PRIMARY KEY (company_id),
    UNIQUE KEY uk_company_code (company_code),
    UNIQUE KEY uk_company_name (name),
    KEY idx_company_city (city)
) ENGINE=InnoDB COMMENT='出品公司表';

CREATE TABLE actors (
    actor_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '演员主键',
    full_name VARCHAR(100) NOT NULL COMMENT '演员姓名',
    birth_date DATE NOT NULL COMMENT '出生日期',
    PRIMARY KEY (actor_id),
    UNIQUE KEY uk_actor_identity (full_name, birth_date),
    KEY idx_actor_name (full_name)
) ENGINE=InnoDB COMMENT='演员表';

CREATE TABLE directors (
    director_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '导演主键',
    full_name VARCHAR(100) NOT NULL COMMENT '导演姓名',
    birth_date DATE NOT NULL COMMENT '出生日期',
    PRIMARY KEY (director_id),
    UNIQUE KEY uk_director_identity (full_name, birth_date),
    KEY idx_director_name (full_name)
) ENGINE=InnoDB COMMENT='导演表';

CREATE TABLE genres (
    genre_id INT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '类别主键',
    genre_name VARCHAR(50) NOT NULL COMMENT '类别名称',
    PRIMARY KEY (genre_id),
    UNIQUE KEY uk_genre_name (genre_name)
) ENGINE=InnoDB COMMENT='电影类别表';

CREATE TABLE movies (
    movie_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '电影主键',
    movie_code VARCHAR(20) NOT NULL COMMENT '电影业务编号',
    title VARCHAR(200) NOT NULL COMMENT '电影名称',
    release_year SMALLINT UNSIGNED NOT NULL COMMENT '发行年份',
    duration_minutes SMALLINT UNSIGNED NOT NULL COMMENT '时长（分钟）',
    production_company_id BIGINT UNSIGNED NOT NULL COMMENT '出品公司外键',
    synopsis TEXT NULL COMMENT '情节概要',
    poster_url VARCHAR(500) NULL COMMENT '海报地址',
    PRIMARY KEY (movie_id),
    UNIQUE KEY uk_movie_code (movie_code),
    KEY idx_movie_title (title),
    KEY idx_movie_release_year (release_year),
    KEY idx_movie_company (production_company_id),
    CONSTRAINT chk_movie_release_year
        CHECK (release_year BETWEEN 1888 AND 2100),
    CONSTRAINT chk_movie_duration
        CHECK (duration_minutes BETWEEN 1 AND 600),
    CONSTRAINT fk_movies_company
        FOREIGN KEY (production_company_id)
        REFERENCES production_companies (company_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='电影表';

CREATE TABLE movie_genres (
    movie_id BIGINT UNSIGNED NOT NULL COMMENT '电影外键',
    genre_id INT UNSIGNED NOT NULL COMMENT '类别外键',
    PRIMARY KEY (movie_id, genre_id),
    KEY idx_movie_genres_genre (genre_id),
    CONSTRAINT fk_movie_genres_movie
        FOREIGN KEY (movie_id)
        REFERENCES movies (movie_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_movie_genres_genre
        FOREIGN KEY (genre_id)
        REFERENCES genres (genre_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='电影与类别关联表';

CREATE TABLE movie_directors (
    movie_id BIGINT UNSIGNED NOT NULL COMMENT '电影外键',
    director_id BIGINT UNSIGNED NOT NULL COMMENT '导演外键',
    PRIMARY KEY (movie_id, director_id),
    KEY idx_movie_directors_director (director_id),
    CONSTRAINT fk_movie_directors_movie
        FOREIGN KEY (movie_id)
        REFERENCES movies (movie_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_movie_directors_director
        FOREIGN KEY (director_id)
        REFERENCES directors (director_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='电影与导演关联表';

CREATE TABLE roles (
    role_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '角色主键',
    movie_id BIGINT UNSIGNED NOT NULL COMMENT '电影外键',
    actor_id BIGINT UNSIGNED NOT NULL COMMENT '演员外键',
    role_name VARCHAR(100) NOT NULL COMMENT '角色名称',
    billing_order SMALLINT UNSIGNED NULL COMMENT '演员署名顺序',
    PRIMARY KEY (role_id),
    UNIQUE KEY uk_role_movie_name (movie_id, role_name),
    KEY idx_roles_actor_movie (actor_id, movie_id),
    CONSTRAINT chk_roles_billing_order
        CHECK (billing_order IS NULL OR billing_order BETWEEN 1 AND 50),
    CONSTRAINT fk_roles_movie
        FOREIGN KEY (movie_id)
        REFERENCES movies (movie_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_roles_actor
        FOREIGN KEY (actor_id)
        REFERENCES actors (actor_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='角色表';

CREATE TABLE narrations (
    narration_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '旁白主键',
    movie_id BIGINT UNSIGNED NOT NULL COMMENT '电影外键',
    actor_id BIGINT UNSIGNED NOT NULL COMMENT '演员外键',
    sequence_no SMALLINT UNSIGNED NOT NULL COMMENT '旁白顺序',
    content TEXT NOT NULL COMMENT '旁白内容',
    PRIMARY KEY (narration_id),
    UNIQUE KEY uk_narration_movie_sequence (movie_id, sequence_no),
    KEY idx_narrations_actor (actor_id),
    CONSTRAINT chk_narration_sequence
        CHECK (sequence_no BETWEEN 1 AND 99),
    CONSTRAINT fk_narrations_movie
        FOREIGN KEY (movie_id)
        REFERENCES movies (movie_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_narrations_actor
        FOREIGN KEY (actor_id)
        REFERENCES actors (actor_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE=InnoDB COMMENT='旁白表';

CREATE TABLE accounts (
    account_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '账户主键',
    username VARCHAR(64) NOT NULL COMMENT '登录账号',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希',
    role ENUM('admin', 'user') NOT NULL COMMENT '角色',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '注册时间',
    PRIMARY KEY (account_id),
    UNIQUE KEY uk_accounts_username (username)
) ENGINE=InnoDB COMMENT='系统账户表';

CREATE TABLE movie_ratings (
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

CREATE TABLE movie_reviews (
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
