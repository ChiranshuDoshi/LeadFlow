-- Fictional reps. Replace hubspot_owner_id with real owner ids when going live.
INSERT INTO leadflow.reps (name, email, hubspot_owner_id, slack_handle, segment, region, daily_capacity) VALUES
    ('Avery Collins', 'avery@leadflow.example', '1001', 'avery',  'enterprise', 'northeast', 40),
    ('Jordan Patel',  'jordan@leadflow.example', '1002', 'jordan', 'enterprise', 'west',      40),
    ('Riley Chen',    'riley@leadflow.example',  '1003', 'riley',  'growth',     'northeast', 60),
    ('Morgan Diaz',   'morgan@leadflow.example', '1004', 'morgan', 'growth',     'southeast', 60),
    ('Sam Okafor',    'sam@leadflow.example',    '1005', 'sam',    'growth',     'west',      60),
    ('Casey Nguyen',  'casey@leadflow.example',  '1006', 'casey',  'emerging',   'central',   80),
    ('Taylor Brooks', 'taylor@leadflow.example', '1007', 'taylor', 'emerging',   'southeast', 80);
