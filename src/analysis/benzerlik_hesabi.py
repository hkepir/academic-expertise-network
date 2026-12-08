"""
Benzerlik hesapları.

Jaccard: |A ∩ B| / |A ∪ B|
    {ML, CV, NLP} ve {ML, NLP, Robotics} -> 2 / 4 = 0.5

Performans karşılaştırması için (Ödev 4.4) iki yöntem:
    (a) brute_force_similarities   : tüm n(n-1)/2 çifti karşılaştırır       -> O(n²)
    (b) inverted_index_similarities: alan -> hocalar sözlüğü ile yalnızca
                                     en az bir ortak alanı olan çiftler     -> çok daha hızlı
İki yöntem AYNI sonucu üretmelidir (testlerde doğrulanır).
"""
import math

from collections.abc import Iterable

from src.models import Academic

from itertools import combinations

# (id_a, id_b) -> skor; id_a < id_b olacak şekilde sıralı anahtar
PairScores = dict[tuple[str, str], float]


def jaccard(a: set[str], b: set[str]) -> float:
    """İki çalışma alanı kümesi arasındaki Jaccard benzerliğini (0.0 - 1.0) hesaplar.

    Formül: |A ∩ B| / |A ∪ B| (ortak alan sayısı / toplam farklı alan sayısı).
    Örnek : {"ML", "CV", "NLP"} ve {"ML", "NLP", "Robotics"} -> 2 / 4 = 0.5.
    İki küme de boşsa sıfıra bölme hatası vermemek için 0.0 döndürür.

    Projede kullanım yeri:
        - brute_force_similarities ve top_similar içinde iki hocayı kıyaslarken,
        - Sorgu 10 (Danışman önerisi) içinde öğrencinin ilgi alanları ile hocayı kıyaslarken,
        - Sorgu 7 (Benzer üniversiteler - jaccard modu) içinde.
    """
    # İki küme de boşsa birleşim 0 olacağı için sıfıra bölme hatasını önle
    if not a and not b:
        return 0.0
    # Kesişim eleman sayısını (ortak alanlar) birleşim eleman sayısına böl
    return len(a & b) / len(a | b)


def jaccard_from_counts(common: int, size_a: int, size_b: int) -> float:
    """Kümelerin kendisi yerine eleman sayılarından Jaccard benzerliğini hesaplar.

    Formül: ortak / (|A| + |B| - ortak).
    Örnek : common=2, size_a=3, size_b=3 -> 2 / (3 + 3 - 2) = 0.5.

    Neden ayrı bir fonksiyon olarak var?
        inverted_index_similarities ve benzerlik grafı kurulumunda elimizde zaten
        her çiftin ortak alan sayısı (common) ve hocaların alan sayıları vardır.
        Kümeleri tekrar tekrar kesiştirmeden doğrudan sayılarla hızlı hesap yapar.
    """
    # Küme birleşim formülü: |A ∪ B| = |A| + |B| - |A ∩ B|
    union_size = size_a + size_b - common
    # Birleşim boyutu 0 veya negatifse geçerli bir benzerlik hesaplanamaz
    if union_size <= 0:
        return 0.0
    return common / union_size


def cosine_similarity(vec_a: dict[str, float], vec_b: dict[str, float]) -> float:
    """Seyrek vektörler (alan -> hoca sayısı) arasında kosinüs benzerliği.

    Sorgu 7'de (Benzer üniversiteler) kullanılır. Jaccard'dan farklı olarak:
      1) Her alanda kaç hoca çalıştığını (ağırlığı) hesaba katar,
      2) Bölümün toplam hoca sayısından etkilenmez; büyük ve küçük bölümleri
         alan dağılım oranlarına göre adil şekilde karşılaştırır.
    """
    # Sözlüklerden herhangi biri boşsa ortak alan olamaz
    if not vec_a or not vec_b:
        return 0.0

    # 1. Adım: İki sözlükte de ortak olan alanların ağırlıklarını çarpıp topla (Pay)
    dot_product = 0.0
    for area, weight_a in vec_a.items():
        if area in vec_b:
            weight_b = vec_b[area]
            dot_product += weight_a * weight_b

    # Hiç ortak alan çıkmadıysa devam etmeye gerek yok
    if dot_product == 0.0:
        return 0.0

    # 2. Adım: Her iki sözlüğün ağırlıklarının kareleri toplamının karekökünü bul (Payda)
    squared_sum_a = 0.0
    for weight_a in vec_a.values():
        squared_sum_a += weight_a ** 2
    length_a = math.sqrt(squared_sum_a)

    squared_sum_b = 0.0
    for weight_b in vec_b.values():
        squared_sum_b += weight_b ** 2
    length_b = math.sqrt(squared_sum_b)

    if length_a == 0.0 or length_b == 0.0:
        return 0.0

    # 3. Adım: Payı paydaya bölerek 0.0 ile 1.0 arasındaki benzerlik skorunu döndür
    return dot_product / (length_a * length_b)


def build_inverted_index(academics: Iterable[Academic]) -> dict[str, set[str]]:
    """Hoca -> alanlar bilgisini tersine çevirip Alan -> {hoca ID'leri} sözlüğü kurar.

    Örnek çıktı:
        {
            "Machine Learning": {"T1", "T2"},
            "Robotics": {"T2", "T3"},
        }

    Neden kullanılır?
        Kitapların arkasındaki kavram dizini gibi çalışır. Ortak alanı olmayan hoca
        çiftleriyle vakit kaybetmek yerine, yalnızca aynı alan başlığı altında buluşan
        hocaları hızlıca bulmamızı sağlar (inverted_index_similarities kullanır).
    """
    # Örn: {"Machine Learning": {"T1", "T2"}, "Robotics": {"T2", "T3"}}
    area_to_academics: dict[str, set[str]] = {}

    for academic in academics:
        for area in academic.areas:
            # Bu alan sözlükte ilk kez görülüyorsa boş bir küme aç
            if area not in area_to_academics:
                area_to_academics[area] = set()
            # Akademisyenin kimliğini bu alanın kümesine ekle
            area_to_academics[area].add(academic.id)

    return area_to_academics


def brute_force_similarities(academics: list[Academic], min_score: float = 0.0) -> PairScores:
    """(a) Kaba kuvvet yöntemi: Tüm akademisyen çiftlerini tek tek gezerek Jaccard hesaplar.

    Çalışma şekli ve karmaşıklığı:
        n akademisyen için tüm n*(n-1)/2 ikili kombinasyonu dener -> O(n²).
        Yalnızca ortak alanı bulunan (score > 0) ve min_score alt sınırını geçen
        çiftleri {(kucuk_id, buyuk_id): skor} sözlüğü olarak döndürür.

    Neden kullanılır?
        Ödev 4.4 performans testinde (performans.py) hızlı yöntemle süre/işlem sayısı
        karşılaştırması yapmak ve hızlı yöntemin doğruluğunu test etmek için referanstır.
    """
    pair_scores: PairScores = {}

    # Listedeki tüm ikili akademisyen kombinasyonlarını tek tek gez: n*(n-1)/2 çift
    for academic_a, academic_b in combinations(academics, 2):
        # Aynı kişinin kaydı yanlışlıkla iki kez geldiyse atla
        if academic_a.id == academic_b.id:
            continue

        score = jaccard(academic_a.areas, academic_b.areas)

        # Yalnızca ortak alanı olan (score > 0) ve alt sınırı geçen çiftleri kaydet
        if score > 0.0 and score >= min_score:
            if academic_a.id < academic_b.id:
                pair_key = (academic_a.id, academic_b.id)
            else:
                pair_key = (academic_b.id, academic_a.id)
            pair_scores[pair_key] = score

    return pair_scores


def inverted_index_similarities(academics: list[Academic], min_score: float = 0.0) -> PairScores:
    """(b) Ters indeks yöntemi: Yalnızca en az 1 ortak alanı olan çiftlerin Jaccard skorunu hesaplar.

    Çalışma şekli:
        1) build_inverted_index ile her alanda çalışan hocaların listesini çıkarır.
        2) Aynı alan kutusundaki hoca çiftlerinin ortak alan sayacını (common_counts) +1 artırır;
           böylece hiç ortak alanı olmayan çiftlere bir kez bile bakılmaz.
        3) Sayacı dolan çiftler için jaccard_from_counts ile skoru hesaplar.

    Önemli kural:
        brute_force_similarities ile BİREBİR AYNI {(kucuk_id, buyuk_id): skor} sözlüğünü
        çok daha kısa sürede üretir (Ödev 4.4 performans karşılaştırmasının hızlı yöntemi).
    """
    # 1. Adım: Her akademisyenin toplam alan sayısını ID'sine göre kaydet
    area_counts: dict[str, int] = {}
    for academic in academics:
        area_counts[academic.id] = len(academic.areas)

    # 2. Adım: Ters indeksi kur (alan -> o alandaki hoca ID'leri)
    area_to_academics = build_inverted_index(academics)

    # 3. Adım: Aynı alanda buluşan hoca çiftlerinin ortak alan sayacını +1 artır
    common_counts: dict[tuple[str, str], int] = {}
    for academic_ids in area_to_academics.values():
        # ID'leri sıraladığımız için her (id_a, id_b) çiftinde id_a < id_b garantidir
        sorted_ids = sorted(academic_ids)
        for pair_key in combinations(sorted_ids, 2):
            common_counts[pair_key] = common_counts.get(pair_key, 0) + 1

    # 4. Adım: Yalnızca ortak alanı çıkmış çiftler için Jaccard skorunu hesapla
    pair_scores: PairScores = {}
    for (id_a, id_b), common_count in common_counts.items():
        score = jaccard_from_counts(common_count, area_counts[id_a], area_counts[id_b])
        if score > 0.0 and score >= min_score:
            pair_scores[(id_a, id_b)] = score

    return pair_scores


def top_similar(target: Academic, academics: list[Academic], top_n: int = 5) -> list[tuple[Academic, float]]:
    """Seçilen tek bir akademisyene (target) çalışma alanı olarak en çok benzeyen ilk `top_n` kişiyi bulur.

    Çalışma şekli:
        - Tüm n*(n-1)/2 tabloyu kurmak yerine yalnızca `target` hocayı diğer hocalarla kıyaslar (O(n)).
        - Hedef hocanın kendisini ve ortak alanı olmayanları (score == 0) hariç tutar.
        - Sonuçları önce Jaccard skoruna göre büyükten küçüğe, eşitlikte ada göre sıralar.

    Projede kullanım yeri:
        Sorgu 5 (Menü 7: "En benzer 5 akademisyen").
    """
    if top_n <= 0:
        return []

    scored_academics: list[tuple[Academic, float]] = []
    for candidate in academics:
        # Hedef akademisyenin kendisini atla
        if candidate.id == target.id:
            continue

        score = jaccard(target.areas, candidate.areas)
        # Yalnızca en az 1 ortak alanı olanları ekle
        if score > 0.0:
            scored_academics.append((candidate, score))

    # Önce skora göre büyükten küçüğe, eşitlik durumunda ada göre alfabetik sırala
    scored_academics.sort(key=lambda item: (-item[1], item[0].name))
    return scored_academics[:top_n]
