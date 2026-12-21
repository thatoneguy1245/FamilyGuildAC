# custom/files: ready-made patch files

Anything placed in this folder is copied into the patch as-is, keeping its
folder names. Use it for files the pipeline does not generate itself, for
example:

- `DBFilesClient/CharStartOutfit.dbc` (hand-edited for a custom race)
- `Interface/GlueXML/CharacterCreate.xml` (character-creation screen changes)
- `Interface/Icons/...` custom icons

Do not put Spell.dbc, Item.dbc, ChrRaces.dbc or ChrClasses.dbc here if the
pipeline already builds them from the .yaml files; the build stops instead of
overwriting. Never commit Blizzard's own files (DBC and MPQ files are ignored
by git).
