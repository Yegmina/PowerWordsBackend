-- Create translation table for Finnish to English
CREATE TABLE IF NOT EXISTS translations_fi_en (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_word VARCHAR(500) NOT NULL,
    target_word VARCHAR(500) NOT NULL,
    usage_count INTEGER DEFAULT 0,
    context TEXT,
    priority INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    created_by UUID,
    is_verified BOOLEAN DEFAULT FALSE
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_fi_en_source_word ON translations_fi_en(source_word);
CREATE INDEX IF NOT EXISTS idx_fi_en_verified ON translations_fi_en(is_verified);
CREATE INDEX IF NOT EXISTS idx_fi_en_usage ON translations_fi_en(usage_count DESC);
CREATE INDEX IF NOT EXISTS idx_fi_en_priority ON translations_fi_en(priority DESC);

-- Create translation table for English to Finnish
CREATE TABLE IF NOT EXISTS translations_en_fi (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_word VARCHAR(500) NOT NULL,
    target_word VARCHAR(500) NOT NULL,
    usage_count INTEGER DEFAULT 0,
    context TEXT,
    priority INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    created_by UUID,
    is_verified BOOLEAN DEFAULT FALSE
);

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_en_fi_source_word ON translations_en_fi(source_word);
CREATE INDEX IF NOT EXISTS idx_en_fi_verified ON translations_en_fi(is_verified);
CREATE INDEX IF NOT EXISTS idx_en_fi_usage ON translations_en_fi(usage_count DESC);
CREATE INDEX IF NOT EXISTS idx_en_fi_priority ON translations_en_fi(priority DESC);

-- Insert some initial verified translations for Finnish to English
INSERT INTO translations_fi_en (source_word, target_word, is_verified, priority, created_by)
VALUES 
    ('moi', 'hi', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('moi', 'hello', true, 90, '00000000-0000-0000-0000-000000000000'),
    ('kiitos', 'thank you', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('kiitos', 'thanks', true, 90, '00000000-0000-0000-0000-000000000000'),
    ('kyllä', 'yes', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('ei', 'no', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('hyvä', 'good', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('huono', 'bad', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('iso', 'big', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('pieni', 'small', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('kissa', 'cat', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('koira', 'dog', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('talo', 'house', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('auto', 'car', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('vesi', 'water', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('ruoka', 'food', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('ystävä', 'friend', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('kirja', 'book', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('puu', 'tree', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('kukka', 'flower', true, 100, '00000000-0000-0000-0000-000000000000')
ON CONFLICT DO NOTHING;

-- Insert reverse translations for English to Finnish
INSERT INTO translations_en_fi (source_word, target_word, is_verified, priority, created_by)
VALUES 
    ('hi', 'moi', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('hello', 'moi', true, 90, '00000000-0000-0000-0000-000000000000'),
    ('hello', 'hei', true, 95, '00000000-0000-0000-0000-000000000000'),
    ('thank you', 'kiitos', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('thanks', 'kiitos', true, 90, '00000000-0000-0000-0000-000000000000'),
    ('yes', 'kyllä', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('no', 'ei', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('good', 'hyvä', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('bad', 'huono', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('big', 'iso', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('small', 'pieni', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('cat', 'kissa', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('dog', 'koira', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('house', 'talo', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('car', 'auto', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('water', 'vesi', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('food', 'ruoka', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('friend', 'ystävä', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('book', 'kirja', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('tree', 'puu', true, 100, '00000000-0000-0000-0000-000000000000'),
    ('flower', 'kukka', true, 100, '00000000-0000-0000-0000-000000000000')
ON CONFLICT DO NOTHING;

-- Create a view to see translation statistics
CREATE OR REPLACE VIEW translation_stats AS
SELECT 
    'fi_en' as language_pair,
    COUNT(*) as total_translations,
    SUM(CASE WHEN is_verified THEN 1 ELSE 0 END) as verified_count,
    SUM(usage_count) as total_usage,
    AVG(usage_count) as avg_usage
FROM translations_fi_en
UNION ALL
SELECT 
    'en_fi' as language_pair,
    COUNT(*) as total_translations,
    SUM(CASE WHEN is_verified THEN 1 ELSE 0 END) as verified_count,
    SUM(usage_count) as total_usage,
    AVG(usage_count) as avg_usage
FROM translations_en_fi;
