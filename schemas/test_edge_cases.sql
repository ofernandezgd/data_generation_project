-- Edge Cases Test Schema - Tests various edge cases and special scenarios
-- This schema tests unusual data types, complex constraints, and edge cases

CREATE TABLE edge_case_table (
    id INTEGER PRIMARY KEY,
    empty_string VARCHAR(100) DEFAULT '',
    null_string VARCHAR(100),
    very_long_string TEXT,
    zero_decimal DECIMAL(10,2) DEFAULT 0.00,
    negative_number INTEGER DEFAULT -1,
    very_large_number BIGINT,
    boolean_true BOOLEAN DEFAULT TRUE,
    boolean_false BOOLEAN DEFAULT FALSE,
    boolean_null BOOLEAN,
    date_past DATE DEFAULT '1900-01-01',
    date_future DATE DEFAULT '2099-12-31',
    date_null DATE,
    timestamp_past TIMESTAMP DEFAULT '1900-01-01 00:00:00',
    timestamp_future TIMESTAMP DEFAULT '2099-12-31 23:59:59',
    timestamp_null TIMESTAMP,
    json_empty JSONB DEFAULT '{}',
    json_complex JSONB DEFAULT '{"nested": {"array": [1, 2, 3], "string": "test"}}',
    json_null JSONB,
    uuid_test UUID DEFAULT gen_random_uuid(),
    uuid_null UUID,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE constraint_test (
    id INTEGER PRIMARY KEY,
    unique_field VARCHAR(50) UNIQUE,
    not_null_field VARCHAR(100) NOT NULL,
    check_positive INTEGER CHECK (check_positive > 0),
    check_range INTEGER CHECK (check_range BETWEEN 1 AND 100),
    check_enum VARCHAR(10) CHECK (check_enum IN ('A', 'B', 'C')),
    check_multiple INTEGER CHECK (check_multiple > 0 AND check_multiple < 1000),
    default_value VARCHAR(50) DEFAULT 'default',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE foreign_key_test (
    id INTEGER PRIMARY KEY,
    parent_id INTEGER REFERENCES constraint_test(id),
    self_reference INTEGER REFERENCES foreign_key_test(id),
    cascade_delete INTEGER REFERENCES constraint_test(id) ON DELETE CASCADE,
    set_null_delete INTEGER REFERENCES constraint_test(id) ON DELETE SET NULL,
    restrict_delete INTEGER REFERENCES constraint_test(id) ON DELETE RESTRICT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE data_type_test (
    id INTEGER PRIMARY KEY,
    -- Numeric types
    smallint_field SMALLINT,
    integer_field INTEGER,
    bigint_field BIGINT,
    decimal_field DECIMAL(10,3),
    numeric_field NUMERIC(15,5),
    real_field REAL,
    double_field DOUBLE PRECISION,
    
    -- Character types
    char_field CHAR(10),
    varchar_field VARCHAR(255),
    text_field TEXT,
    
    -- Date/Time types
    date_field DATE,
    time_field TIME,
    timestamp_field TIMESTAMP,
    timestamptz_field TIMESTAMPTZ,
    interval_field INTERVAL,
    
    -- Boolean
    boolean_field BOOLEAN,
    
    -- Network types
    inet_field INET,
    cidr_field CIDR,
    macaddr_field MACADDR,
    
    -- UUID
    uuid_field UUID,
    
    -- JSON
    json_field JSON,
    jsonb_field JSONB,
    
    -- Arrays
    int_array INTEGER[],
    text_array TEXT[],
    jsonb_array JSONB[],
    
    -- Special
    bytea_field BYTEA,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE performance_test (
    id INTEGER PRIMARY KEY,
    indexed_field VARCHAR(100),
    non_indexed_field VARCHAR(100),
    searchable_text TEXT,
    numeric_field INTEGER,
    date_field DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for performance testing
CREATE INDEX idx_performance_indexed ON performance_test(indexed_field);
CREATE INDEX idx_performance_numeric ON performance_test(numeric_field);
CREATE INDEX idx_performance_date ON performance_test(date_field);
CREATE INDEX idx_performance_text ON performance_test USING gin(to_tsvector('english', searchable_text));

CREATE TABLE edge_case_relationships (
    id INTEGER PRIMARY KEY,
    parent_id INTEGER REFERENCES edge_case_table(id),
    constraint_id INTEGER REFERENCES constraint_test(id),
    fk_id INTEGER REFERENCES foreign_key_test(id),
    data_type_id INTEGER REFERENCES data_type_test(id),
    performance_id INTEGER REFERENCES performance_test(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

