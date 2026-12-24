package jp.tools.kabumobile;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class JpStocksTest {
    private static Map<String, String> sample() {
        Map<String, String> m = new LinkedHashMap<>();
        m.put("7203", "トヨタ自動車");
        m.put("7201", "日産自動車");
        m.put("285A", "キオクシアホールディングス");
        m.put("1305", "ｉＦｒｅｅＥＴＦ　ＴＯＰＩＸ");
        return m;
    }

    @Test
    public void search_byCodePrefix() {
        List<YahooParser.Hit> h = JpStocks.search(sample(), "720", 10);
        assertEquals(2, h.size());
        assertEquals("7203.T", h.get(0).symbol);
    }

    @Test
    public void search_byNameAndFullWidth() {
        assertEquals("7203.T", JpStocks.search(sample(), "トヨタ", 10).get(0).symbol);
        assertEquals("1305.T", JpStocks.search(sample(), "topix", 10).get(0).symbol);
        assertEquals("285A.T", JpStocks.search(sample(), "285a", 10).get(0).symbol);
    }

    @Test
    public void search_limitAndEmpty() {
        assertEquals(1, JpStocks.search(sample(), "自動車", 1).size());
        assertEquals(0, JpStocks.search(sample(), " ", 10).size());
    }
}