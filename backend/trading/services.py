from datetime import time
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from accounts.models import Account
from market.engine import get_price
from market.models import Asset
from portfolio.models import Position

from .models import Order, Transaction

CENT = Decimal("0.01")
QUANTITY_QUANTUM = Decimal("0.00000001")


def _decimal(value):
    if not isinstance(value, Decimal):
        value = Decimal(str(value))
    return value


def _round_money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def is_market_open(at=None):
    at = timezone.localtime(at or timezone.now())
    if at.weekday() >= 5:
        return False
    market_open = time.fromisoformat(settings.MARKET_OPEN_TIME)
    market_close = time.fromisoformat(settings.MARKET_CLOSE_TIME)
    return market_open <= at.time().replace(tzinfo=None) < market_close


def _reject(account, asset, side, quantity, message):
    order = Order.objects.create(
        account=account,
        asset=asset,
        side=side,
        order_type=Order.OrderType.MARKET,
        status=Order.Status.REJECTED,
        quantity=quantity,
    )
    order.rejection_message = message
    return order


def _reserved_sell_quantity(account, asset, exclude_order_id=None):
    orders = Order.objects.filter(
        account=account,
        asset=asset,
        side=Order.Side.SELL,
        status=Order.Status.PENDING,
    )
    if exclude_order_id is not None:
        orders = orders.exclude(pk=exclude_order_id)
    return sum(
        (order.reserved_quantity for order in orders),
        Decimal("0"),
    )


def _record_snapshot(account, at):
    from portfolio.services import create_snapshot

    return create_snapshot(account, at=at)


@transaction.atomic
def execute_market_order(account_id, asset_ticker, side, quantity, at=None):
    quantity = _decimal(quantity)
    if quantity <= 0:
        raise ValueError("A quantidade deve ser maior que zero.")
    if side not in (Order.Side.BUY, Order.Side.SELL):
        raise ValueError("Lado de ordem inválido.")

    account = Account.objects.select_for_update().get(pk=account_id)
    asset = Asset.objects.get(ticker=asset_ticker, is_active=True)
    at = at or timezone.now()

    if not is_market_open(at):
        return _reject(account, asset, side, quantity, "O pregão está fechado.")

    price = get_price(asset, at)
    gross = _round_money(quantity * price)
    fee = _round_money(gross * settings.BROKERAGE_FEE_RATE)
    order = Order.objects.create(
        account=account,
        asset=asset,
        side=side,
        order_type=Order.OrderType.MARKET,
        status=Order.Status.PENDING,
        quantity=quantity,
        execution_price=price,
        fee=fee,
    )

    if side == Order.Side.BUY:
        total_cost = gross + fee
        if account.balance < total_cost:
            order.status = Order.Status.REJECTED
            order.save(update_fields=("status", "updated_at"))
            order.rejection_message = "Saldo insuficiente para executar a compra."
            return order
        position, created = Position.objects.get_or_create(
            account=account,
            asset=asset,
            defaults={"quantity": quantity, "average_price": price},
        )
        if not created:
            total_quantity = position.quantity + quantity
            position.average_price = _round_money(
                (position.quantity * position.average_price + quantity * price)
                / total_quantity
            )
            position.quantity = total_quantity.quantize(QUANTITY_QUANTUM)
            position.save(update_fields=("quantity", "average_price", "updated_at"))
        account.balance -= total_cost
        account.save(update_fields=("balance", "updated_at"))
        realized_profit = Decimal("0.00")
    else:
        try:
            position = Position.objects.get(account=account, asset=asset)
        except Position.DoesNotExist:
            order.status = Order.Status.REJECTED
            order.save(update_fields=("status", "updated_at"))
            order.rejection_message = "Não há posição disponível para venda."
            return order
        available_quantity = position.quantity - _reserved_sell_quantity(account, asset)
        if available_quantity < quantity:
            order.status = Order.Status.REJECTED
            order.save(update_fields=("status", "updated_at"))
            order.rejection_message = "Quantidade insuficiente para venda."
            return order
        realized_profit = _round_money(
            (price - position.average_price) * quantity
        )
        account.balance += gross - fee
        account.save(update_fields=("balance", "updated_at"))
        remaining_quantity = position.quantity - quantity
        if remaining_quantity == 0:
            position.delete()
        else:
            position.quantity = remaining_quantity
            position.save(update_fields=("quantity", "updated_at"))

    Transaction.objects.create(
        account=account,
        asset=asset,
        side=side,
        quantity=quantity,
        price=price,
        fee=fee,
        realized_profit=realized_profit,
    )
    order.status = Order.Status.EXECUTED
    order.save(update_fields=("status", "updated_at"))
    _record_snapshot(account, at)
    return order


@transaction.atomic
def place_limit_order(account_id, asset_ticker, side, quantity, limit_price):
    quantity = _decimal(quantity)
    limit_price = _decimal(limit_price).quantize(CENT, rounding=ROUND_HALF_UP)
    if quantity <= 0:
        raise ValueError("A quantidade deve ser maior que zero.")
    if limit_price <= 0:
        raise ValueError("O preço limite deve ser maior que zero.")
    if side not in (Order.Side.BUY, Order.Side.SELL):
        raise ValueError("Lado de ordem inválido.")

    account = Account.objects.select_for_update().get(pk=account_id)
    asset = Asset.objects.get(ticker=asset_ticker, is_active=True)
    reserved_cash = Decimal("0.00")
    reserved_quantity = Decimal("0.00000000")
    rejection = None

    if side == Order.Side.BUY:
        estimated_total = _round_money(quantity * limit_price)
        estimated_fee = _round_money(estimated_total * settings.BROKERAGE_FEE_RATE)
        reserved_cash = estimated_total + estimated_fee
        if account.balance < reserved_cash:
            rejection = "Saldo insuficiente para reservar a compra limitada."
    else:
        try:
            position = Position.objects.get(account=account, asset=asset)
        except Position.DoesNotExist:
            rejection = "Não há posição disponível para reservar a venda."
        else:
            available_quantity = position.quantity - _reserved_sell_quantity(
                account, asset
            )
            if available_quantity < quantity:
                rejection = "Quantidade insuficiente para reservar a venda."
            else:
                reserved_quantity = quantity

    order = Order.objects.create(
        account=account,
        asset=asset,
        side=side,
        order_type=Order.OrderType.LIMIT,
        status=Order.Status.REJECTED if rejection else Order.Status.PENDING,
        quantity=quantity,
        limit_price=limit_price,
        reserved_cash=reserved_cash if not rejection and side == Order.Side.BUY else 0,
        reserved_quantity=reserved_quantity if not rejection else 0,
    )
    if rejection:
        order.rejection_message = rejection
        return order

    if side == Order.Side.BUY:
        account.balance -= reserved_cash
        account.save(update_fields=("balance", "updated_at"))
    return order


@transaction.atomic
def cancel_order(account_id, order_id):
    account = Account.objects.select_for_update().get(pk=account_id)
    order = Order.objects.select_for_update().get(pk=order_id, account=account)
    if order.status != Order.Status.PENDING:
        raise ValueError("Somente ordens pendentes podem ser canceladas.")

    if order.side == Order.Side.BUY:
        account.balance += order.reserved_cash
        account.save(update_fields=("balance", "updated_at"))
        order.reserved_cash = Decimal("0.00")
    else:
        order.reserved_quantity = Decimal("0.00000000")
    order.status = Order.Status.CANCELLED
    order.save(
        update_fields=(
            "status",
            "reserved_cash",
            "reserved_quantity",
            "updated_at",
        )
    )
    return order


@transaction.atomic
def _execute_limit_order(order_id, at):
    initial_order = Order.objects.select_related("asset").get(pk=order_id)
    account = Account.objects.select_for_update().get(pk=initial_order.account_id)
    order = Order.objects.select_for_update().select_related("asset").get(pk=order_id)
    if order.status != Order.Status.PENDING:
        return order

    price = get_price(order.asset, at)
    should_execute = (
        price <= order.limit_price
        if order.side == Order.Side.BUY
        else price >= order.limit_price
    )
    if not should_execute:
        return order

    gross = _round_money(order.quantity * price)
    fee = _round_money(gross * settings.BROKERAGE_FEE_RATE)
    position = Position.objects.select_for_update().filter(
        account=account, asset=order.asset
    ).first()

    if order.side == Order.Side.BUY:
        total_cost = gross + fee
        if order.reserved_cash < total_cost:
            raise ValueError("A reserva da ordem não cobre o custo de execução.")
        if position is None:
            Position.objects.create(
                account=account,
                asset=order.asset,
                quantity=order.quantity,
                average_price=price,
            )
        else:
            total_quantity = position.quantity + order.quantity
            position.average_price = _round_money(
                (
                    position.quantity * position.average_price
                    + order.quantity * price
                )
                / total_quantity
            )
            position.quantity = total_quantity.quantize(QUANTITY_QUANTUM)
            position.save(update_fields=("quantity", "average_price", "updated_at"))
        account.balance += order.reserved_cash - total_cost
        account.save(update_fields=("balance", "updated_at"))
    else:
        if position is None or position.quantity < order.quantity:
            raise ValueError("A posição reservada para a venda não está disponível.")
        position.quantity -= order.quantity
        if position.quantity == 0:
            position.delete()
        else:
            position.save(update_fields=("quantity", "updated_at"))
        account.balance += gross - fee
        account.save(update_fields=("balance", "updated_at"))

    order.execution_price = price
    order.fee = fee
    order.reserved_cash = Decimal("0.00")
    order.reserved_quantity = Decimal("0.00000000")
    order.status = Order.Status.EXECUTED
    order.save(
        update_fields=(
            "execution_price",
            "fee",
            "reserved_cash",
            "reserved_quantity",
            "status",
            "updated_at",
        )
    )
    realized_profit = (
        _round_money((price - position.average_price) * order.quantity)
        if order.side == Order.Side.SELL and position
        else Decimal("0.00")
    )
    Transaction.objects.create(
        account=account,
        asset=order.asset,
        side=order.side,
        quantity=order.quantity,
        price=price,
        fee=fee,
        realized_profit=realized_profit,
    )
    _record_snapshot(account, at)
    return order


def process_pending_orders(asset_ticker=None, at=None):
    at = at or timezone.now()
    if not is_market_open(at):
        return []
    pending = Order.objects.filter(
        status=Order.Status.PENDING,
        order_type=Order.OrderType.LIMIT,
    )
    if asset_ticker:
        pending = pending.filter(asset__ticker=asset_ticker)
    order_ids = list(pending.order_by("created_at", "pk").values_list("pk", flat=True))
    return [_execute_limit_order(order_id, at) for order_id in order_ids]
