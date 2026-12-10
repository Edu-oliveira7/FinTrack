from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from accounts.views import (
    CurrentAccountView,
    CsrfTokenView,
    LoginView,
    LogoutView,
    RefreshView,
    RegisterView,
    ResetAccountView,
)
from market.views import (
    AssetDetailView,
    AssetListView,
    asset_history,
    market_overview,
)
from portfolio.views import (
    PortfolioPerformanceView,
    PortfolioView,
    TransactionListView,
)
from portfolio.social_views import (
    NotificationViewSet,
    PriceAlertViewSet,
    WatchlistViewSet,
)
from ranking.views import RankingView
from trading.views import OrderCancelView, OrderListCreateView

from .exceptions import page_not_found, server_error

handler404 = page_not_found
handler500 = server_error

router = DefaultRouter()
router.register("watchlist", WatchlistViewSet, basename="watchlist")
router.register("alerts", PriceAlertViewSet, basename="alerts")
router.register("notifications", NotificationViewSet, basename="notifications")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/register/", RegisterView.as_view(), name="auth-register"),
    path("api/auth/csrf/", CsrfTokenView.as_view(), name="auth-csrf"),
    path("api/auth/login/", LoginView.as_view(), name="auth-login"),
    path("api/auth/refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("api/auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("api/auth/me/", CurrentAccountView.as_view(), name="auth-me"),
    path("api/account/reset/", ResetAccountView.as_view(), name="account-reset"),
    path("api/orders/", OrderListCreateView.as_view(), name="order-list"),
    path(
        "api/orders/<int:pk>/cancel/",
        OrderCancelView.as_view(),
        name="order-cancel",
    ),
    path("api/portfolio/", PortfolioView.as_view(), name="portfolio"),
    path(
        "api/portfolio/performance/",
        PortfolioPerformanceView.as_view(),
        name="portfolio-performance",
    ),
    path("api/transactions/", TransactionListView.as_view(), name="transactions"),
    path("api/ranking/", RankingView.as_view(), name="ranking"),
    path("api/", include(router.urls)),
    path("api/market/overview/", market_overview, name="market-overview"),
    path("api/assets/", AssetListView.as_view(), name="asset-list"),
    path("api/assets/<str:ticker>/", AssetDetailView.as_view(), name="asset-detail"),
    path(
        "api/assets/<str:ticker>/history/",
        asset_history,
        name="asset-history",
    ),
]
