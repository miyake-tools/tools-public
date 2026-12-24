package jp.tools.kabumobile;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

public class FxTest {
    private static final double RATE_USD = 161.627;
    private static final double RATE_KRW = 0.1208;

    @Test
    public void toYen_convertsAndRoundsUsdQuote() {
        Quote usd = new Quote("ANT", "アンソロピック", "USD", 137.85, 148.50, 150, 136, 1000, 200, 0, 1L);
        Quote yen = Fx.toYen(usd, RATE_USD);
        assertEquals("JPY", yen.currency);
        assertEquals(22280, yen.price, 1e-9);       // 137.85 × 161.627 = 22,280.28 → 22,280
        assertEquals(0, yen.low52, 1e-9);            // 値なし（0）は 0 のまま
        assertEquals(1000, yen.volume);
        assertEquals("アンソロピック", yen.name);
    }

    @Test
    public void toYen_keepsSmallValuesWithOneDecimal() {
        assertEquals(17.2, Fx.roundYen(17.23), 1e-9);
        assertEquals(1430, Fx.roundYen(11840 * RATE_KRW), 1e-9);
    }

    @Test
    public void toYen_convertsChartValues() {
        assertArrayEquals(new double[]{1208, 0}, Fx.toYen(new double[]{10000, 0}, RATE_KRW), 1e-9);
    }

    @Test
    public void needsConversion_onlyForeignCurrencies() {
        assertTrue(Fx.needsConversion("USD"));
        assertTrue(Fx.needsConversion("KRW"));
        assertFalse(Fx.needsConversion("JPY"));
        assertFalse(Fx.needsConversion(""));
        assertFalse(Fx.needsConversion(null));
    }

    @Test
    public void texts() {
        assertEquals("USDJPY=X", Fx.pairSymbol("usd"));
        assertEquals("161.63", Fx.rateText(RATE_USD));
        assertEquals("0.1208", Fx.rateText(RATE_KRW));
        assertEquals("ドル", Fx.unitName("USD"));
    }
}
