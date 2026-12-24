package jp.tools.kabumobile;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;

import org.json.JSONException;
import org.junit.Test;

import java.util.List;

public class YahooParserTest {
    private static final String CHART = "{\"chart\":{\"result\":[{\"meta\":{\"symbol\":\"7203.T\","
            + "\"currency\":\"JPY\",\"regularMarketPrice\":3573.0,\"chartPreviousClose\":3440.0,"
            + "\"shortName\":\"TOYOTA MOTOR CORP\",\"regularMarketDayHigh\":3590.0,"
            + "\"regularMarketVolume\":26996000,\"regularMarketTime\":1797921000},"
            + "\"timestamp\":[1,2,3],\"indicators\":{\"quote\":[{\"close\":[10.0,null,12.5]}]}}],\"error\":null}}";

    @Test
    public void chart_readsMetaAndSkipsNulls() throws JSONException {
        YahooParser.Chart c = YahooParser.chart(CHART);
        assertEquals("7203.T", c.quote.symbol);
        assertEquals("TOYOTA MOTOR CORP", c.quote.name);
        assertEquals(3573.0, c.quote.price, 1e-9);
        assertEquals(3440.0, c.quote.prevClose, 1e-9);
        assertEquals(26_996_000L, c.quote.volume);
        assertArrayEquals(new long[]{1, 3}, c.times);
        assertArrayEquals(new double[]{10.0, 12.5}, c.closes, 1e-9);
    }

    @Test
    public void chart_indexHasNoCurrency() throws JSONException {
        YahooParser.Chart c = YahooParser.chart(CHART.replace("7203.T", "^N225"));
        assertEquals("", c.quote.currency);
    }

    @Test(expected = JSONException.class)
    public void chart_noResultThrows() throws JSONException {
        YahooParser.chart("{\"chart\":{\"result\":null,\"error\":{\"code\":\"Not Found\"}}}");
    }

    @Test
    public void search_keepsOnlyJpUsKrStocksAndEtfs() throws JSONException {
        String json = "{\"quotes\":["
                + "{\"symbol\":\"AAPL\",\"quoteType\":\"EQUITY\",\"shortname\":\"Apple Inc.\"},"
                + "{\"symbol\":\"SAAPL=F\",\"quoteType\":\"FUTURE\",\"shortname\":\"fut\"},"
                + "{\"symbol\":\"AAPL.TO\",\"quoteType\":\"EQUITY\",\"shortname\":\"cdr\"},"
                + "{\"symbol\":\"7203.T\",\"quoteType\":\"EQUITY\",\"shortname\":\"TOYOTA\"},"
                + "{\"symbol\":\"0120J0.KS\",\"quoteType\":\"ETF\",\"shortname\":\"BNK\"}]}";
        List<YahooParser.Hit> hits = YahooParser.search(json);
        assertEquals(3, hits.size());
        assertEquals("AAPL", hits.get(0).symbol);
        assertEquals("7203.T", hits.get(1).symbol);
        assertEquals("0120J0.KS", hits.get(2).symbol);
    }

    @Test
    public void searchJapanese_keepsOnlyUsStocks() throws JSONException {
        String html = "<html><script>window.__PRELOADED_STATE__ = {\"mainSearchList\":{\"results\":["
                + "{\"detailLink\":\"/quote/2788.T\",\"code\":\"2788\",\"name\":\"アップルインターナショナル(株)\"},"
                + "{\"detailLink\":\"/quote/AAPL\",\"code\":\"AAPL\",\"flagName\":\"US\",\"name\":\"アップル\"},"
                + "{\"detailLink\":\"/quote/ANT\",\"code\":\"ANT\",\"flagName\":\"US\",\"name\":\"アンソロピック\"}"
                + "]}};</script><div>…</div></html>";
        List<YahooParser.Hit> hits = YahooParser.searchJapanese(html);
        assertEquals(2, hits.size());
        assertEquals("AAPL", hits.get(0).symbol);
        assertEquals("アンソロピック", hits.get(1).name);
    }

    @Test
    public void searchJapanese_readsMobilePage() throws JSONException {
        String html = "<script>window.__PRELOADED_STATE__ = {\"searchList\":{\"items\":["
                + "{\"link\":\"/quote/NVDA\",\"code\":\"NVDA\",\"countryCode\":\"US\",\"name\":\"エヌビディア\"},"
                + "{\"link\":\"/quote/1584.T\",\"code\":\"1584\",\"name\":\"KODEXサムスン\"}"
                + "]}}</script>";
        List<YahooParser.Hit> hits = YahooParser.searchJapanese(html);
        assertEquals(1, hits.size());
        assertEquals("NVDA", hits.get(0).symbol);
        assertEquals("エヌビディア", hits.get(0).name);
    }

    @Test(expected = JSONException.class)
    public void searchJapanese_pageWithoutStateThrows() throws JSONException {
        YahooParser.searchJapanese("<html>メンテナンス中</html>");
    }
}