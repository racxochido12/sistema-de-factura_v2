from decimal import Decimal

import pytest

from core.dinero import (
    a_centavos, a_decimal, de_centavos, formato_cantidad, formato_moneda, redondear,
)
from core.excepciones import ErrorValidacion
from core.servicios import calcular_totales, importe_partida
from core.validaciones import email_valido, rfc_valido, validar_cliente, validar_producto


class TestDinero:
    def test_float_no_arrastra_error_binario(self):
        assert a_decimal(0.1) * 3 == Decimal("0.3")

    def test_redondeo_comercial(self):
        assert redondear("2.675") == Decimal("2.68")
        assert redondear("0.005") == Decimal("0.01")

    def test_centavos_ida_y_vuelta(self):
        assert a_centavos("12.34") == 1234
        assert de_centavos(1234) == Decimal("12.34")
        assert de_centavos(None) == Decimal("0.00")

    def test_formatos(self):
        assert formato_moneda(Decimal("1234.5")) == "$1,234.50"
        assert formato_cantidad(Decimal("2.500")) == "2.5"
        assert formato_cantidad(Decimal("100")) == "100"

    def test_valor_invalido(self):
        with pytest.raises(ValueError):
            a_decimal("abc")


class TestServicios:
    def test_importe_partida(self):
        assert importe_partida("0.10", 3) == Decimal("0.30")
        assert importe_partida("850", "2.5") == Decimal("2125.00")

    def test_totales(self):
        t = calcular_totales([{"precio": "100", "cantidad": 2}, {"precio": "0.10", "cantidad": 3}], 16)
        assert t.subtotal == Decimal("200.30")
        assert t.iva == Decimal("32.05")
        assert t.total == Decimal("232.35")

    def test_totales_sin_iva_y_vacio(self):
        assert calcular_totales([], 16).total == Decimal("0.00")
        assert calcular_totales([{"precio": "10", "cantidad": 1}], 0).total == Decimal("10.00")


class TestValidaciones:
    @pytest.mark.parametrize("rfc", ["XAXX010101000", "CEJ0101019Z3", "eku9003173c9", "PEHC-800101-AB1"])
    def test_rfc_valido(self, rfc):
        assert rfc_valido(rfc)

    @pytest.mark.parametrize("rfc", ["", "ABC", "XAXX011301000", "12345678901234"])
    def test_rfc_invalido(self, rfc):
        assert not rfc_valido(rfc)

    def test_email(self):
        assert email_valido("a@b.com")
        assert not email_valido("sin-arroba.com")
        assert not email_valido("a@b")

    def test_validar_cliente_acumula_errores(self):
        with pytest.raises(ErrorValidacion) as e:
            validar_cliente("", "MAL", "x")
        assert str(e.value).count("\n") == 2

    def test_validar_producto(self):
        validar_producto("Algo", "1")
        with pytest.raises(ErrorValidacion):
            validar_producto("Algo", "0")
