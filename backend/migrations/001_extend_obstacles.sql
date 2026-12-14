
BEGIN;

-- Extend obstacle lifecycle statuses
ALTER TABLE public.obstacles
DROP CONSTRAINT obstacles_status_check;

ALTER TABLE public.obstacles
ADD CONSTRAINT obstacles_status_check
CHECK (
    status IN (
        'pending',
        'verified',
        'rejected',
        'resolved'
    )
);

-- Add modification timestamp
ALTER TABLE public.obstacles
ADD COLUMN updated_at TIMESTAMPTZ
NOT NULL DEFAULT NOW();

-- Add verification timestamp
ALTER TABLE public.obstacles
ADD COLUMN verified_at TIMESTAMPTZ;

-- Restrict obstacle types
ALTER TABLE public.obstacles
ADD CONSTRAINT obstacles_type_check
CHECK (
    type IN (
        'stairs',
        'high_curb',
        'blocked_path',
        'missing_ramp',
        'broken_sidewalk',
        'steep_slope',
        'narrow_path',
        'curb',
        'construction',
        'ramp',
        'accessible_crossing',
        'other'
    )
);

-- Index for duplicate detection
CREATE INDEX idx_obstacles_type_status
ON public.obstacles (type, status);

-- Automatically maintain updated_at
CREATE FUNCTION public.update_obstacle_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_obstacles_updated_at
BEFORE UPDATE ON public.obstacles
FOR EACH ROW
EXECUTE FUNCTION public.update_obstacle_timestamp();

COMMIT;
