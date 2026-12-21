"""Extended WDBC (WoW 3.3.5a build 12340) binary reader/writer.

Unlike the minimal uint32-only wdbc.py, this module also handles packed/mixed
WDBC layouts required for custom races, classes, and HD model packs:
  - Standard uint32 DBCs: ChrRaces (69I), ChrClasses (60I), CharSections (10I),
    SkillRaceClassInfo (8I), Spell (234I), CreatureModelData (28I),
    CreatureDisplayInfo (16I), CharHairGeosets (6I), CharHairTextures (8I),
    CharacterFacialHairStyles (8I), BarberShopStyle (40I)
  - CharBaseInfo.dbc:     2 uint8 fields  (fmt="<2B", record_size=2)
  - CharStartOutfit.dbc:  77 mixed fields (fmt="<I4B72i", record_size=296)
"""
import struct

DBC_FORMATS = {
    "ChrRaces.dbc": ("<69I", 69),
    "ChrClasses.dbc": ("<60I", 60),
    "CharBaseInfo.dbc": ("<2B", 2),
    "CharStartOutfit.dbc": ("<I4B72i", 77),
    "CharSections.dbc": ("<10I", 10),
    "SkillRaceClassInfo.dbc": ("<8I", 8),
    "Spell.dbc": ("<234I", 234),
    "CreatureModelData.dbc": ("<28I", 28),
    "CreatureDisplayInfo.dbc": ("<16I", 16),
    "CharHairGeosets.dbc": ("<6I", 6),
    "CharHairTextures.dbc": ("<8I", 8),
    "CharacterFacialHairStyles.dbc": ("<8I", 8),
    "BarberShopStyle.dbc": ("<40I", 40),
}


class DBC:
    def __init__(self, fmt, fields, records, strings=b"\x00"):
        self.fmt = fmt
        self.fields = fields
        self.record_size = struct.calcsize(fmt)
        self.records = [list(r) for r in records]
        self.strings = bytearray(strings if strings else b"\x00")
        self._str_index = self._build_string_index()

    def _build_string_index(self):
        idx = {}
        pos = 0
        raw = bytes(self.strings)
        while pos < len(raw):
            end = raw.find(b"\x00", pos)
            if end == -1:
                break
            try:
                s = raw[pos:end].decode("utf-8")
                idx.setdefault(s, pos)
            except UnicodeDecodeError:
                pass
            pos = end + 1
        return idx

    @classmethod
    def load(cls, path, fmt=None):
        with open(path, "rb") as fh:
            data = fh.read()
        if len(data) < 20:
            raise ValueError(f"{path}: file too small for WDBC header")
        magic, n_recs, n_fields, rec_size, str_size = struct.unpack_from("<4s4I", data, 0)
        if magic != b"WDBC":
            raise ValueError(f"{path}: invalid magic {magic!r} (expected b'WDBC')")
        if fmt is None:
            if rec_size != n_fields * 4:
                raise ValueError(
                    f"{path}: non-uint32 record size ({rec_size} != {n_fields}*4); "
                    "pass an explicit struct fmt"
                )
            fmt = f"<{n_fields}I"
        expected_size = struct.calcsize(fmt)
        if rec_size != expected_size:
            raise ValueError(
                f"{path}: record_size={rec_size}, expected {expected_size} for fmt={fmt}"
            )
        recs = []
        off = 20
        for _ in range(n_recs):
            recs.append(list(struct.unpack_from(fmt, data, off)))
            off += rec_size
        strings = data[off : off + str_size]
        return cls(fmt, n_fields, recs, strings)

    def save(self, path):
        with open(path, "wb") as fh:
            fh.write(
                struct.pack(
                    "<4s4I",
                    b"WDBC",
                    len(self.records),
                    self.fields,
                    self.record_size,
                    len(self.strings),
                )
            )
            for r in self.records:
                fh.write(struct.pack(self.fmt, *r))
            fh.write(bytes(self.strings))

    def get_string(self, off):
        if off <= 0 or off >= len(self.strings):
            return ""
        end = self.strings.index(0, off)
        return self.strings[off:end].decode("utf-8")

    def add_string(self, s):
        if not s:
            return 0
        if s in self._str_index:
            return self._str_index[s]
        off = len(self.strings)
        self.strings += s.encode("utf-8") + b"\x00"
        self._str_index[s] = off
        return off

    def find(self, rid, col=0):
        return next((r for r in self.records if r[col] == rid), None)

    def max_id(self, col=0):
        return max((r[col] for r in self.records), default=0)
