-- Version 4: the group of a top-level field (a "[Group]" line in taxonomy.txt), used to group the tabs.
-- Only a display label: the field tree itself stays at most three levels deep.

ALTER TABLE fields ADD COLUMN grp TEXT;
