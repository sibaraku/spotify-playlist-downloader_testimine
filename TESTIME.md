# Osa A – Rakenduse analüüs

**Eesmärk:** laadida Spotify esitusloendi lood alla MP3-vormingus.

**Peamised funktsioonid:**

- Spotify esitusloendi URL-i töötlemine ja lugude laadimine;
- lugude otsimine mitmest välisest heliallikast;
- kandidaatide sobivuse arvutamine Spotify metainfo põhjal;
- lugude allalaadimine, MP3-teisendamine ja ID3-infoga varustamine;
- kaanepildi lisamine ja ZIP-arhiivi loomimine.

**Mida saab ühiktestidega testada:**

- URL-i ja vigaste sisendite kontrollimist;
- teksti normaliseerimist ja failinimede puhastamist;
- kestuse eri vormingute töötlemist;
- kandidaatide skoorimist, järjestamist ja remiks-versioonide karistamist;
- vigaste või puuduvate andmete töötlemist.

**Mida oleks parem testida mõne muu meetodiga:**

- rakenduse kasutajaliidest brauseritestis;
- failide allalaadimist ja tegelikku FFmpeg-teisendamist;
- Spotify API ning väliste muusikateenuste ühendusi;
- Server-Sent Events päringuid ja mitme töö paralleelset töötlemist.

# Osa B – Testplaan

| Nr | Testjuhtum | Testimise sammud | Oodatav tulemus |
|---:|---|---|---|
| 1 | Ametlik kandidaat saab kõrgeima skoori | 1. Loo lugu „Never Gonna Give You Up“ – Rick Astley. 2. Lisa ametlik video ja cover-versioon. 3. Käivita `rank_candidates`. | Ametlik kandidaat on esimesel kohal ja tema skoor on üle 0,8. |
| 2 | Cover-versioon ja vale artist karistatakse | 1. Loo Spotify lugu. 2. Loo kandidaat pealkirjaga „Cover“. 3. Kasuta teist artisti ja lühemat kestust. 4. Käivita `score_candidate`. | Skoor on alla 0,6 ning vastuses sisaldub märksõna `cover`. |
| 3 | Radio Edit ei ole eraldi karistatud, kui see kuulub algloo pealkirja juurde | 1. Loo lugu „Sun Is Shining (Radio Edit)“. 2. Lisa sarnase nimega kandidaat. 3. Käivita `score_candidate`. | Skoor on üle 0,8 ning karistuslist on tühi. |
| 4 | Puuduv kestus säilitab neutraalse skoori | 1. Loo Spotify lugu koos kestusega. 2. Lisa kandidaat kestusega `None`. 3. Käivita skoorimine. | `duration_score` on `0.55` ning lõplik skoor jääb vahemikku 0–1. |
| 5 | Seotud kandidaat asetseb õigesti järjekorras | 1. Lisa originaalkandidaat ja remiks. 2. Käivita `rank_candidates`. | Originaalkandidaat on remiksist eespool. |
| 6 | Vigane vigane kandidaat | 1. Anna `score_candidate` funktsioonile `candidate=None`. 2. Püüa viga. | Tõstetakse `ValueError`, mitte `AttributeError`. |
| 7 | Vigane SpotifyTrack | 1. Anna `position=0`. 2. Anna `duration_ms=-1`. | Pydantic tõstab `ValidationError`. |
| 8 | Vigane kestuse sisend | 1. Anna parserile tekstid „abc“, „nan“, „inf“. 2. Anna negatiivne arv `-5`. | Kõik kuusituated tagastavad `None`. |
| 9 | Spotify URL-i vigane formaat | 1. Anna albumi URL või nullitaoline tekst. | `parse_playlist_id` tagastab `None`. |
| 10 | Duplikaatfaili nime äärejuhtum | 1. Loo fail `song.mp3`. 2. Käivita `unique_path`. | Tagastatakse `song (2).mp3`. |

# Osa C – Ühiktestid

Ühiktestide fail: [backend/tests/test_core.py](./backend/tests/test_core.py)

Testide käivitamine Windowsis:

```powershell
cd backend
python -m pytest -q
```

### 1. `test_normalize_text_removes_accents_and_punctuation`

```python
def test_normalize_text_removes_accents_and_punctuation():
    assert normalize_text("  Bjork - Jóga & Musique!  ") == "bjork joga and musique"
```

Positiivne test. Kontrollib aktsentide eemaldamist, väiketähekujuks teisendamist ja kirjavahemärkide asendamist.

### 2. `test_strip_feat_removes_featured_artist`

```python
def test_strip_feat_removes_featured_artist():
    assert strip_feat("Tants (feat. Artist)") == "Tants"
```

Positiivne test. Kontrollib kaasartistide märgendi eemaldamist.

### 3. `test_parse_duration_accepts_supported_formats`

```python
def test_parse_duration_accepts_supported_formats():
    cases = [(213.0, 213.0), ("213", 213.0),
             ("3:33", 213.0), ("1:02:03", 3723.0)]
    for raw, expected in cases:
        assert parse_duration_seconds(raw) == expected
```

Positiivne test. Kontrollib arvu, tekstilise sekundi ja kahe ning kolme osaga kestuse vorminguid.

### 4. `test_parse_duration_rejects_invalid_input`

```python
def test_parse_duration_rejects_invalid_input():
    for raw in [None, "", "abc", "nan", "inf", -5]:
        assert parse_duration_seconds(raw) is None
```

Negatiivne ja vigase sisendi test. Kontrollib tühja, mittearvulise, erindväärtusega ja negatiivset sisendit.

### 5. `test_parse_playlist_id_accepts_spotify_url`

```python
def test_parse_playlist_id_accepts_spotify_url():
    url = "https://open.spotify.com/intl-et/playlist/37i9dQZF1DXcBWIGoYBM5M"
    assert parse_playlist_id(url) == "37i9dQZF1DXcBWIGoYBM5M"
```

Positiivne test. Kontrollib rahvusvahelise Spotify domeeni toetust.

### 6. `test_parse_playlist_id_rejects_text_without_playlist`

```python
def test_parse_playlist_id_rejects_text_without_playlist():
    assert parse_playlist_id("https://open.spotify.com/album/ABC123") is None
```

Negatiivne test. Albumi URL ei tohi esitusloendi identifikaatori eraldamisele sobida.

### 7. `test_sanitize_filename_handles_empty_and_invalid_characters`

```python
def test_sanitize_filename_handles_empty_and_invalid_characters():
    assert sanitize_filename("") == "untitled"
    assert sanitize_filename(' bad:name\\file?.mp3 ') == "badnamefile.mp3"
```

Äärejuhtum ja vigase sisendi test. Kontrollib tühja ning failinimes keelatud märke sisaldavat sisendit.

### 8. `test_spotify_track_rejects_negative_duration_and_position`

```python
def test_spotify_track_rejects_negative_duration_and_position():
    with pytest.raises(ValidationError):
        SpotifyTrack(position=0, title="Test", artists="Artist", duration_ms=-1)
```

Negatiivne vigase sisendi test. Kontrollib loomisandmete piire.

### 9. `test_score_candidate_rejects_none_candidate_input`

```python
def test_score_candidate_rejects_none_candidate_input():
    track = SpotifyTrack(position=1, title="Signal",
                         artists="Artist", album="Album",
                         duration_ms=180000)
    with pytest.raises(ValueError, match="candidate"):
        score_candidate(None, track)
```

Negatiivne vigase sisendi test. Kontrollib, et puuduv kandidaat annab selge `ValueError` vea.

### 10. `test_unique_path_adds_number_when_file_exists`

```python
def test_unique_path_adds_number_when_file_exists(tmp_path: Path):
    existing = tmp_path / "song.mp3"
    existing.write_bytes(b"test")
    assert unique_path(tmp_path, "song.mp3") == tmp_path / "song (2).mp3"
```

Äärejuhtum. Kontrollib olemasoleva faili korral järgmise vabalt kasutatava failinime loomist.

## Tulemuse kontroll

Sihitud käsk backend-kaustast:

```powershell
python -m pytest -q
```

Tulemus:

```text
10 passed
```

# Osa D – Vigade leidmine

**Probleem:** `score_candidate(None, track)` ei kontrollinud sisendit. Tulemus oli ebamäärane `AttributeError: 'NoneType' object has no attribute 'title'`.

**Kuidas probleemi leidsin:** Lisasin vigase sisendi ühiktesti ja käivitasin projekti backend-testid.

**Sisend:**

```python
score_candidate(None, track)
```

**Oodatav tulemus:** Funktsioon tõstab selge veateatega `ValueError("candidate must not be None")`.

**Tegelik tulemus:** Paranduse järel tõstetakse `ValueError`, mis kirjeldab vigast sisendit. Enne parandust tekkis `AttributeError`, sest kood üritas lugeda atribuuti `candidate.title`.

# Osa F – Refleksioon

1. **Mida uut avastasite teise inimese koodi testides?**

Avastasin, et funktsioonid võivad vigase sisendi või puuduvate andmete korral anda ebamäärase vea. Samuti oli oluline kontrollida pikkuse, kestuse ja failinime äärejuhtumeid.

2. **Kas enda kirjutatud testid oleksid selle vea leidnud?**

Jah. Kui vigase kandidaadi testi oleks projekt algusest peale olemas olnud, oleks `None` väärtuse käitlemise puuduolev kontroll kohe avastatud.

3. **Milline test oli kõige kasulikum ja miks?**

`test_score_candidate_rejects_none_candidate_input` oli kõige kasulikum, sest see kontrollib kasutaja või API vigast sisendit ja määrab, millist erindit süsteem peab tagastama.

4. **Mida muudaksite enda projektis pärast teise inimese tagasisidet?**

Pärast tagasisidet parandaksin vigaste sisendite käsitlemist. Kui kasutaja saadab vigase JSON-i, peaks server tagastama 400 Bad Request, mitte 500 Internal Server Error. Lisaks lisaksin rohkem teste vigaste ja ootamatute sisendite jaoks, et sellised probleemid oleksid enne ülesande esitamist avastatud.