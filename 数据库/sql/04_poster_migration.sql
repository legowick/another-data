USE movie_industry_db;

ALTER TABLE movies
    ADD COLUMN poster_url VARCHAR(500) NULL COMMENT '海报地址' AFTER synopsis;
