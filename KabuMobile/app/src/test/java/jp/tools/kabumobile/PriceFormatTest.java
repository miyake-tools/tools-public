package jp.tools.kabumobile;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

public class PriceFormatTest {
    private static Quote q(String cur, double price, double prev) {
        return new Quote("X", "x", cur, price, prev, 0, 0, 0, 0, 0, 0);
    }

    @Test
    public void price_perCurrency() {
        assertEquals("3,573", PriceFormat.price(3573, "JPY"));
        assertEquals("1,234.5", PriceFormat.price(1234.5, "JPY"));
        assertEquals("341.54", PriceFormat.price(341.54, "USD"));
        assertEquals("178,900", PriceFormat.price(178900, "KRW"));
    }

    @Test
    public void change_upDownFlat() {
        assertEquals("+133（+3.87%）", PriceFormat.change(q("JPY", 3573, 3440)));
        assertEquals("-0.47（-0.14%）", PriceFormat.change(q("USD", 341.54, 342.01)));
        assertEquals("±0（±0.00%）", PriceFormat.change(q("KRW", 100, 100)));
        assertEquals("—", PriceFormat.change(q("JPY", 100, 0)));
    }

    @Test
    public void direction_signs() {
        assertEquals(1, PriceFormat.direction(q("JPY", 2, 1)));
        assertEquals(-1, PriceFormat.direction(q("JPY", 1, 2)));
        assertEquals(0, PriceFormat.direction(q("JPY", 1, 1)));
    }

    @Test
    public void volume_units() {
        assertEquals("—", PriceFormat.volume(0));
        assertEquals("9,999", PriceFormat.volume(9999));
        assertEquals("2,699万", PriceFormat.volume(26_996_000));
        assertEquals("1.2億", PriceFormat.volume(121_459_300));
    }

    @Test
    public void symbol_perCurrency() {
        assertEquals("¥", PriceFormat.symbol("JPY"));
        assertEquals("$", PriceFormat.symbol("USD"));
        assertEquals("₩", PriceFormat.symbol("KRW"));
        assertEquals("EUR ", PriceFormat.symbol("EUR"));
    }

    @Test
    public void index_noYenMarkTwoDecimals() {
        assertEquals("", PriceFormat.symbol(""));
        assertEquals("50,412.87", PriceFormat.price(50412.87, ""));
    }
}