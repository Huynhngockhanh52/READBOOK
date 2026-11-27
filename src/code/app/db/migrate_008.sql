-- Version 8: how many columns each level lane has on the board of a path, as the admin set it
-- ("trung_cap=3,nang_cao=2"; a level not listed has 1). Empty columns are kept so books can be dropped in.

ALTER TABLE custom_paths ADD COLUMN columns TEXT;
ALTER TABLE path_branches ADD COLUMN columns TEXT;
