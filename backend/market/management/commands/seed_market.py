from decimal import Decimal

from django.core.management.base import BaseCommand

from market.models import Asset


ASSETS = (
    ("PETR4", "Petrobras PN", "Energia", "38.50", "0.025", "0.0002", 14001),
    ("VALE3", "Vale ON", "Mineração", "62.30", "0.028", "0.0001", 14002),
    ("ITUB4", "Itaú Unibanco PN", "Financeiro", "34.75", "0.018", "0.0002", 14003),
    ("WEGE3", "WEG ON", "Indústria", "52.10", "0.020", "0.0003", 14004),
    ("MGLU3", "Magazine Luiza ON", "Varejo", "12.40", "0.045", "0.0001", 14005),
    ("BBAS3", "Banco do Brasil ON", "Financeiro", "28.60", "0.022", "0.0002", 14006),
    ("BTC", "Bitcoin", "Criptoativos", "350000.00", "0.060", "0.0005", 14007),
    ("ETH", "Ethereum", "Criptoativos", "18500.00", "0.065", "0.0005", 14008),
    ("IVVB11", "iShares S&P 500 FIC", "ETF", "340.00", "0.020", "0.0002", 14009),
    ("HGLG11", "CSHG Logística FII", "Imobiliário", "160.00", "0.012", "0.0001", 14010),
)


class Command(BaseCommand):
    help = "Create or update the initial set of fictional market assets."

    def handle(self, *args, **options):
        for ticker, name, sector, price, volatility, trend, seed in ASSETS:
            Asset.objects.update_or_create(
                ticker=ticker,
                defaults={
                    "name": name,
                    "sector": sector,
                    "initial_price": Decimal(price),
                    "volatility": Decimal(volatility),
                    "trend": Decimal(trend),
                    "seed": seed,
                    "is_active": True,
                },
            )
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(ASSETS)} market assets."))
