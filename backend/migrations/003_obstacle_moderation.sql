
CREATE TABLE IF NOT EXISTS obstacle_moderation_history (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    obstacle_id BIGINT NOT NULL
        REFERENCES obstacles(id)
        ON DELETE RESTRICT,

    moderator_id BIGINT NOT NULL
        REFERENCES users(id)
        ON DELETE RESTRICT,

    old_status VARCHAR(20) NOT NULL,

    new_status VARCHAR(20) NOT NULL,

    reason VARCHAR(1000) NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT moderation_valid_transition_check
        CHECK (
            (old_status = 'pending'
                AND new_status IN ('verified', 'rejected'))
            OR
            (old_status = 'verified'
                AND new_status = 'resolved')
        ),

    CONSTRAINT moderation_reason_check
        CHECK (LENGTH(TRIM(reason)) > 0)
);

CREATE INDEX IF NOT EXISTS idx_moderation_history_obstacle
    ON obstacle_moderation_history (
        obstacle_id,
        created_at DESC
    );

CREATE INDEX IF NOT EXISTS idx_moderation_history_moderator
    ON obstacle_moderation_history (moderator_id);

GRANT SELECT, INSERT
ON TABLE public.obstacle_moderation_history
TO accessway_app;

GRANT USAGE, SELECT
ON SEQUENCE public.obstacle_moderation_history_id_seq
TO accessway_app;