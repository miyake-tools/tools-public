package jp.tools.kabumobile;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.StringReader;
import java.util.List;

public class KrStocksTest {
    private static List<KrStocks.Entry> sample() throws IOException {
        String csv = "シンボル,銘柄名,別名\n"
                + "005930.KS,サムスン電子,三星電子|Samsung Electronics\n"
                + "006400.KS,サムスンSDI,三星|Samsung SDI\n"
                + "005380.KS,現代自動車,ヒョンデ|ヒュンダイ|Hyundai Motor\n"
                + "293490.KQ,カカオゲームズ,Kakao Games\n";
        return KrStocks.parse(new BufferedReader(new StringReader(csv)));
    }

    @Test
    public void parse_readsAllRows() throws IOException {
        List<KrStocks.Entry> e = sample();
        assertEquals(4, e.size());
        assertEquals("293490.KQ", e.get(3).symbol);
        assertEquals("カカオゲームズ", e.get(3).name);
    }

    @Test
    public void search_byKatakanaName() throws IOException {
        List<YahooParser.Hit> h = KrStocks.search(sample(), "サムスン", 10);
        assertEquals(2, h.size());
        assertEquals("005930.KS", h.get(0).symbol);
    }

    @Test
    public void search_byHiraganaAndAlias() throws IOException {
        assertEquals("005930.KS", KrStocks.search(sample(), "さむすん", 10).get(0).symbol);
        assertEquals("005380.KS", KrStocks.search(sample(), "ヒョンデ", 10).get(0).symbol);
        assertEquals("005380.KS", KrStocks.search(sample(), "hyundai", 10).get(0).symbol);
    }

    @Test
    public void search_byCodePrefix() throws IOException {
        assertEquals("293490.KQ", KrStocks.search(sample(), "2934", 10).get(0).symbol);
    }

    @Test
    public void search_noMatchIsEmpty() throws IOException {
        assertTrue(KrStocks.search(sample(), "アップル", 10).isEmpty());
        assertTrue(KrStocks.search(sample(), "  ", 10).isEmpty());
    }
}
