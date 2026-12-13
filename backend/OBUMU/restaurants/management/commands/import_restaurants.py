"""35 restoranlık JSON çıktısını veri kaybı olmadan içe aktarır.

Güvenlik kuralları:
  * Varsayılan DRY-RUN'dır; veritabanına yazmak için --apply gerekir.
  * Hiçbir kayıt silinmez, mevcut hiçbir kayıt GÜNCELLENMEZ (yalnızca eksikler
    eklenir). Komut tekrar çalıştırılırsa aynı kayıtlar ikinci kez eklenmez.
  * Kaynaktaki `restaurant_id`, birincil anahtar olarak korunur; böylece Neon'daki
    kayıtlarla eşleştirme birebir kalır.
  * Aynı id'de FARKLI bir restoran zaten varsa hiçbir şey yazılmadan hata verilir.
  * created_at içe aktarılmaz: kaynak zaman damgası saat dilimi içermiyor ve
    saat dilimi varsayılmaz.
  * average_price kaynakta boştur; uydurma değer yazılmaz.
"""
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.core.management.color import no_style
from django.db import connection, transaction

from restaurants.models import Restaurant

DEFAULT_FILE = (
    Path(__file__).resolve().parents[2] / 'data' / 'public.restaurants.loaded-rows.json'
)


def clean_text(value):
    if value is None:
        return None

    text = str(value).strip()
    return text or None


def parse_decimal(value, field, low=None, high=None):
    text = clean_text(value)

    if text is None:
        return None

    try:
        number = Decimal(text)
    except InvalidOperation:
        raise ValueError(f"{field}: sayı değil ({value!r})")

    if not number.is_finite():
        raise ValueError(f"{field}: geçersiz değer ({value!r})")

    if low is not None and not (low <= number <= high):
        raise ValueError(f"{field}: {low}-{high} aralığı dışında ({value!r})")

    return number


class Command(BaseCommand):
    help = "restaurants JSON çıktısını içe aktarır (varsayılan: dry-run)."

    def add_arguments(self, parser):
        parser.add_argument(
            '--file',
            default=str(DEFAULT_FILE),
            help="JSON dosyası yolu (varsayılan: paketle gelen 35 kayıt).",
        )
        parser.add_argument(
            '--apply',
            action='store_true',
            help="Değişiklikleri gerçekten veritabanına yaz.",
        )

    def handle(self, *args, **options):
        records = self.load_records(Path(options['file']))
        planned, errors = self.plan(records)

        if errors:
            for error in errors:
                self.stderr.write(self.style.ERROR(error))
            raise CommandError(
                f"{len(errors)} sorun bulundu; hiçbir kayıt yazılmadı."
            )

        to_create = [item for item in planned if item['action'] == 'create']
        existing = [item for item in planned if item['action'] == 'exists']
        duplicates = [item for item in planned if item['action'] == 'duplicate']

        for item in duplicates:
            self.stdout.write(self.style.WARNING(item['message']))

        self.stdout.write(
            f"Dosyada {len(records)} kayıt: "
            f"{len(to_create)} yeni, {len(existing)} zaten mevcut, "
            f"{len(duplicates)} olası çift (atlandı)."
        )

        if not options['apply']:
            self.stdout.write(self.style.NOTICE(
                "DRY-RUN: veritabanına yazılmadı. Uygulamak için --apply ekle."
            ))
            return

        with transaction.atomic():
            Restaurant.objects.bulk_create(
                [Restaurant(**item['fields']) for item in to_create]
            )
            self.reset_postgres_sequence()

        self.stdout.write(self.style.SUCCESS(
            f"{len(to_create)} restoran eklendi; hiçbir kayıt silinmedi/değiştirilmedi."
        ))

    # ------------------------------------------------------------------
    def load_records(self, path):
        if not path.exists():
            raise CommandError(f"Dosya bulunamadı: {path}")

        try:
            data = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, ValueError) as exc:
            raise CommandError(f"JSON okunamadı: {exc}")

        if not isinstance(data, list) or not all(isinstance(r, dict) for r in data):
            raise CommandError("JSON, nesnelerden oluşan bir liste olmalı.")

        return data

    def plan(self, records):
        planned, errors = [], []
        seen_ids = set()

        for index, record in enumerate(records, start=1):
            label = f"#{index} ({record.get('name')!r})"

            try:
                fields = self.build_fields(record)
            except ValueError as exc:
                errors.append(f"{label}: {exc}")
                continue

            pk = fields['id']

            if pk in seen_ids:
                errors.append(f"{label}: restaurant_id={pk} dosyada birden fazla.")
                continue

            seen_ids.add(pk)

            current = Restaurant.objects.filter(pk=pk).first()

            if current is not None:
                if current.name.strip().lower() != fields['name'].lower():
                    errors.append(
                        f"{label}: id={pk} veritabanında farklı bir restorana ait "
                        f"({current.name!r}); üzerine yazılmaz."
                    )
                else:
                    planned.append({'action': 'exists', 'fields': fields})
                continue

            twin = Restaurant.objects.filter(
                name__iexact=fields['name'], address=fields['address']
            ).first()

            if twin is not None:
                planned.append({
                    'action': 'duplicate',
                    'fields': fields,
                    'message': (
                        f"{label}: aynı ad+adres id={twin.pk} ile zaten var; "
                        f"çift kayıt oluşmaması için atlandı."
                    ),
                })
                continue

            planned.append({'action': 'create', 'fields': fields})

        return planned, errors

    def build_fields(self, record):
        restaurant_id = record.get('restaurant_id')

        if isinstance(restaurant_id, bool) or not isinstance(restaurant_id, int) \
                or restaurant_id <= 0:
            raise ValueError("restaurant_id pozitif tam sayı olmalı.")

        name = clean_text(record.get('name'))
        address = clean_text(record.get('address'))

        if not name:
            raise ValueError("name boş olamaz.")

        if not address:
            raise ValueError("address boş olamaz.")

        if len(name) > 150:
            raise ValueError("name 150 karakteri aşıyor.")

        phone = clean_text(record.get('phone'))
        package_phone = clean_text(record.get('package_phone'))

        for field, value in (('phone', phone), ('package_phone', package_phone)):
            if value is not None and len(value) > 20:
                raise ValueError(f"{field} 20 karakteri aşıyor.")

        has_delivery = record.get('has_delivery')

        if not isinstance(has_delivery, bool):
            raise ValueError("has_delivery true/false olmalı.")

        return {
            'id': restaurant_id,
            'name': name,
            'address': address,
            'phone': phone,
            'package_phone': package_phone,
            'latitude': parse_decimal(
                record.get('latitude'), 'latitude', Decimal(-90), Decimal(90)
            ),
            'longitude': parse_decimal(
                record.get('longitude'), 'longitude', Decimal(-180), Decimal(180)
            ),
            'average_price': parse_decimal(record.get('average_price'), 'average_price'),
            'opening_hours': clean_text(record.get('opening_hours')),
            'delivery_hours': clean_text(record.get('delivery_hours')),
            'description': clean_text(record.get('description')),
            'has_delivery': has_delivery,
        }

    def reset_postgres_sequence(self):
        """Açık id ile eklenen satırlardan sonra PostgreSQL sayacını ilerletir.

        SQLite'ta gerekmez; PostgreSQL/Neon'da yapılmazsa sonraki ekleme
        mevcut id ile çakışırdı.
        """
        if connection.vendor != 'postgresql':
            return

        # no_style(): self.style terminal renk kodları ekler; bunlar SQL'e
        # karışınca PostgreSQL "syntax error" verir.
        statements = connection.ops.sequence_reset_sql(
            no_style(), [Restaurant]
        )

        with connection.cursor() as cursor:
            for statement in statements:
                cursor.execute(statement)
