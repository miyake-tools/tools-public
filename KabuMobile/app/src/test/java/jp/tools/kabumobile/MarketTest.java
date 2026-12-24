package jp.tools.kabumobile;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

import java.util.Arrays;

public class MarketTest {
    @Test
    public void candidates_japanFourDigits() {
        assertEquals(Arrays.asList("7203.T"), Market.candidates("7203"));
    }

    @Test
    public void candidates_japanNewStyleCodeAndFullWidth() {
        assertEquals(Arrays.asList("285A.T"), Market.candidates("２８５ａ"));
    }

    @Test
    public void candidates_koreaTriesKospiThenKosdaq() {
        assertEquals(Arrays.asList("005930.KS", "005930.KQ"), Market.candidates(" 005930 "));
    }

    @Test
    public void candidates_usTickerUppercased() {
        assertEquals(Arrays.asList("BRK-B"), Market.candidates("brk-b"));
    }

    @Test
    public void candidates_withSuffixKept() {
        assertEquals(Arrays.asList("091990.KQ"), Market.candidates("091990.kq"));
    }

    @Test
    public void candidates_rejectsJapaneseText() {
        assertTrue(Market.candidates("トヨタ").isEmpty());
        assertTrue(Market.candidates("").isEmpty());
    }

    @Test
    public void of_classifiesMarkets() {
        assertEquals(Market.JP, Market.of("7203.T"));
        assertEquals(Market.KR, Market.of("035720.KS"));
        assertEquals(Market.KR, Market.of("293490.KQ"));
        assertEquals(Market.US, Market.of("AAPL"));
        assertEquals(Market.US, Market.of("BRK-B"));
        assertEquals(Market.OTHER, Market.of("AAPL.TO"));
        assertEquals(Market.OTHER, Market.of("SAAPL=F"));
    }

    @Test
    public void shortCode_dropsSuffix() {
        assertEquals("7203", Market.shortCode("7203.T"));
        assertEquals("005930", Market.shortCode("005930.KS"));
        assertEquals("AAPL", Market.shortCode("AAPL"));
    }

    @Test
    public void nikkeiIsIndex() {
        assertEquals(Market.INDEX, Market.of(Market.NIKKEI));
        assertEquals("N225", Market.shortCode(Market.NIKKEI));
    }
}