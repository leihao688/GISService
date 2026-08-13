package org.example.gisservice.util;

import cn.hutool.core.util.StrUtil;
import org.example.gisservice.vo.LegendItem;
import org.w3c.dom.Document;
import org.w3c.dom.Element;
import org.w3c.dom.Node;
import org.w3c.dom.NodeList;
import org.xml.sax.InputSource;

import javax.xml.XMLConstants;
import javax.xml.parsers.DocumentBuilder;
import javax.xml.parsers.DocumentBuilderFactory;
import java.io.StringReader;
import java.util.ArrayList;
import java.util.List;

/**
 * SLD XML 解析器：从 SLD XML 中提取 Rule 级别的图例（颜色 + 标签 + 范围）。
 * 兼容 GeoServer 输出的标准 SLD 1.0 / 1.1 格式。
 */
public final class SldLegendParser {

    private SldLegendParser() {}

    /** 解析 SLD 内容，返回图例列表 */
    public static List<LegendItem> parse(String sldXml) {
        List<LegendItem> result = new ArrayList<>();
        if (StrUtil.isBlank(sldXml)) {
            return result;
        }
        try {
            DocumentBuilderFactory factory = DocumentBuilderFactory.newInstance();
            // 防 XXE
            factory.setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, true);
            factory.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
            DocumentBuilder builder = factory.newDocumentBuilder();
            Document doc = builder.parse(new InputSource(new StringReader(sldXml)));
            doc.getDocumentElement().normalize();

            // 查找所有 Rule（兼容 FeatureTypeStyle 下直接子节点 或 NamedLayer/UserStyle 嵌套）
            NodeList ruleList = doc.getElementsByTagNameNS("*", "Rule");
            for (int i = 0; i < ruleList.getLength(); i++) {
                Element rule = (Element) ruleList.item(i);
                // 跳过无填充/无标题的辅助 Rule
                if (hasFill(rule)) {
                    LegendItem item = parseRule(rule);
                    if (item != null) {
                        result.add(item);
                    }
                }
            }
        } catch (Exception e) {
            // 解析失败返回空列表，让调用方决定是否回退到默认图例
        }
        return result;
    }

    /** 解析单个 Rule：提取名称/颜色/范围 */
    private static LegendItem parseRule(Element rule) {
        String name = textOfFirstChild(rule, "Name");
        String title = textOfFirstChild(rule, "Title");
        // 优先用 Name，没有则用 Title
        String label = StrUtil.isNotBlank(name) ? name : title;

        String color = extractFillColor(rule);
        String range = extractFilterRange(rule, label);

        if (StrUtil.isBlank(color) && StrUtil.isBlank(label) && StrUtil.isBlank(range)) {
            return null;
        }
        if (StrUtil.isBlank(label)) {
            label = range;
        }
        if (StrUtil.isBlank(range)) {
            range = label;
        }
        if (StrUtil.isBlank(color)) {
            color = "#cccccc";
        }
        return new LegendItem(color, label, range);
    }

    /** 提取 fill 颜色（从 PolygonSymbolizer / PointSymbolizer / LineSymbolizer 中） */
    private static String extractFillColor(Element rule) {
        // 遍历 Rule 下所有 CssParameter[name="fill"]
        NodeList cssList = rule.getElementsByTagNameNS("*", "CssParameter");
        for (int i = 0; i < cssList.getLength(); i++) {
            Element css = (Element) cssList.item(i);
            if ("fill".equalsIgnoreCase(css.getAttribute("name"))) {
                String c = css.getTextContent().trim();
                if (StrUtil.isNotBlank(c)) {
                    return normalizeColor(c);
                }
            }
        }
        // SLD 1.1：使用 <Fill><CssParameter>fill</CssParameter></Fill>
        NodeList fillList = rule.getElementsByTagNameNS("*", "Fill");
        for (int i = 0; i < fillList.getLength(); i++) {
            Element fill = (Element) fillList.item(i);
            NodeList children = fill.getElementsByTagNameNS("*", "CssParameter");
            for (int j = 0; j < children.getLength(); j++) {
                Element css = (Element) children.item(j);
                if ("fill".equalsIgnoreCase(css.getAttribute("name"))) {
                    return normalizeColor(css.getTextContent().trim());
                }
            }
        }
        return null;
    }

    /** 将颜色统一为 #RRGGBB 形式 */
    private static String normalizeColor(String c) {
        c = c.trim();
        if (c.startsWith("#")) {
            if (c.length() == 4) {
                // #RGB -> #RRGGBB
                return "#" + c.charAt(1) + c.charAt(1) + c.charAt(2) + c.charAt(2) + c.charAt(3) + c.charAt(3);
            }
            return c.toLowerCase();
        }
        return c.toLowerCase();
    }

    /** 提取 Filter 数值范围（PropertyName + Literal） */
    private static String extractFilterRange(Element rule, String fallback) {
        // 找 ogc:Filter / ogc:And / ogc:PropertyIsBetween / ogc:PropertyIsGreaterThan / ogc:PropertyIsLessThan
        NodeList filterList = rule.getElementsByTagNameNS("*", "Filter");
        if (filterList.getLength() == 0) {
            return null;
        }
        Element filter = (Element) filterList.item(0);
        Element child = firstElement(filter);
        if (child == null) {
            return null;
        }
        String local = child.getLocalName() != null ? child.getLocalName() : child.getTagName();

        switch (local) {
            case "PropertyIsBetween": {
                String prop = textOfFirstChild(child, "PropertyName");
                String lower = textOfFirstChild(child, "LowerBoundary", "Literal");
                String upper = textOfFirstChild(child, "UpperBoundary", "Literal");
                return buildRange(prop, lower, upper);
            }
            case "And": {
                Double lower = null, upper = null;
                String prop = null;
                NodeList children = child.getChildNodes();
                for (int i = 0; i < children.getLength(); i++) {
                    Node n = children.item(i);
                    if (n.getNodeType() != Node.ELEMENT_NODE) continue;
                    Element e = (Element) n;
                    String ln = e.getLocalName() != null ? e.getLocalName() : e.getTagName();
                    String p = textOfFirstChild(e, "PropertyName");
                    String lit = textOfFirstChild(e, "Literal");
                    if (prop == null) prop = p;
                    if ("PropertyIsGreaterThanOrEqualTo".equals(ln) || "PropertyIsGreaterThan".equals(ln)) {
                        lower = parseNum(lit);
                    } else if ("PropertyIsLessThanOrEqualTo".equals(ln) || "PropertyIsLessThan".equals(ln)) {
                        upper = parseNum(lit);
                    }
                }
                return buildRange(prop, fmt(lower), fmt(upper));
            }
            case "PropertyIsGreaterThan":
            case "PropertyIsGreaterThanOrEqualTo": {
                String prop = textOfFirstChild(child, "PropertyName");
                String lit = textOfFirstChild(child, "Literal");
                return buildRange(prop, lit, null);
            }
            case "PropertyIsLessThan":
            case "PropertyIsLessThanOrEqualTo": {
                String prop = textOfFirstChild(child, "PropertyName");
                String lit = textOfFirstChild(child, "Literal");
                return buildRange(prop, null, lit);
            }
            case "PropertyIsEqualTo": {
                String prop = textOfFirstChild(child, "PropertyName");
                String lit = textOfFirstChild(child, "Literal");
                return prop != null && lit != null ? (prop + " = " + lit) : fallback;
            }
            default:
                return null;
        }
    }

    private static String buildRange(String prop, String lower, String upper) {
        if (lower == null && upper == null) return null;
        String range = (lower != null ? lower : "") + " - " + (upper != null ? upper : "");
        // 去掉两端空格/连字符
        range = range.replaceAll("\\s*-\\s*$", "").replaceAll("^\\s*-\\s*", "").trim();
        if (StrUtil.isBlank(range)) return null;
        if (StrUtil.isNotBlank(prop) && !prop.isEmpty()) {
            return prop + ": " + range;
        }
        return range;
    }

    private static boolean hasFill(Element rule) {
        return rule.getElementsByTagNameNS("*", "Fill").getLength() > 0
                || hasCssFill(rule);
    }

    private static boolean hasCssFill(Element rule) {
        NodeList cssList = rule.getElementsByTagNameNS("*", "CssParameter");
        for (int i = 0; i < cssList.getLength(); i++) {
            Element css = (Element) cssList.item(i);
            if ("fill".equalsIgnoreCase(css.getAttribute("name"))) {
                return true;
            }
        }
        return false;
    }

    private static String textOfFirstChild(Element parent, String localName) {
        NodeList children = parent.getChildNodes();
        for (int i = 0; i < children.getLength(); i++) {
            Node n = children.item(i);
            if (n.getNodeType() != Node.ELEMENT_NODE) continue;
            String name = localNameOf(n);
            if (name.equals(localName)) {
                return n.getTextContent().trim();
            }
        }
        return null;
    }

    private static String textOfFirstChild(Element parent, String first, String second) {
        NodeList children = parent.getChildNodes();
        for (int i = 0; i < children.getLength(); i++) {
            Node n = children.item(i);
            if (n.getNodeType() != Node.ELEMENT_NODE) continue;
            if (localNameOf(n).equals(first)) {
                NodeList grandchildren = n.getChildNodes();
                for (int j = 0; j < grandchildren.getLength(); j++) {
                    Node g = grandchildren.item(j);
                    if (g.getNodeType() != Node.ELEMENT_NODE) continue;
                    if (localNameOf(g).equals(second)) {
                        return g.getTextContent().trim();
                    }
                }
            }
        }
        return null;
    }

    private static Element firstElement(Element parent) {
        NodeList children = parent.getChildNodes();
        for (int i = 0; i < children.getLength(); i++) {
            Node n = children.item(i);
            if (n.getNodeType() == Node.ELEMENT_NODE) return (Element) n;
        }
        return null;
    }

    /**
     * 提取元素本地名（去掉命名空间前缀）。
     * 优先 getLocalName()；若 DOM 解析器未开启 namespace-aware，getLocalName() 可能为 null，
     * 此时从 getNodeName() 中去除 {namespace} 前缀。
     */
    private static String localNameOf(Node n) {
        String local = n.getLocalName();
        if (local != null) return local;
        String name = n.getNodeName();
        if (name == null) return "";
        int brace = name.indexOf('}');
        return brace >= 0 ? name.substring(brace + 1) : name;
    }

    private static Double parseNum(String s) {
        if (s == null) return null;
        try { return Double.parseDouble(s.trim()); } catch (Exception e) { return null; }
    }

    private static String fmt(Double d) {
        if (d == null) return null;
        if (d == Math.floor(d) && !Double.isInfinite(d)) {
            return String.valueOf(d.longValue());
        }
        return String.valueOf(d);
    }
}
