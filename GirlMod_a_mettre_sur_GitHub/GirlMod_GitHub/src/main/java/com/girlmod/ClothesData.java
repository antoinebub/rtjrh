package com.girlmod;

import com.google.gson.Gson;
import java.io.InputStreamReader;
import java.util.*;

/** Lit clothes.json (généré par generate.py). */
public final class ClothesData {
    public static class EffectSpec { public String id; public int amp; }
    public static class Clothing {
        public String id, asset, slot, style;
        public int tier, flow, color;   // flow : 0 rigide, 1 léger, 2 flottant ; color : couleur principale (RGB)
        public List<EffectSpec> effects;
    }
    public static class Style { public String id; public EffectSpec set_bonus; }
    public static class Held { public String id; public List<EffectSpec> effects; }
    public static class TreatEffect { public String id; public int amp; public int seconds; }
    public static class Treat {
        public String id; public boolean drink; public int nutrition; public float saturation;
        public List<TreatEffect> effects;
    }
    /** Panneau de tissu animé (voir ClothManager). */
    public static class Cloth { public String kind, tex, style; public double len, rest, k, c, ro, fo, y, w; }
    public static class Simple { public String id; }
    private static class Root {
        List<Style> styles; List<Clothing> clothes; List<Held> held; List<Treat> treats; List<Simple> hair; List<Simple> cushions; List<Simple> misc; java.util.Map<String, Cloth> cloth;
    }

    public static final List<Clothing> CLOTHES = new ArrayList<>();
    public static final Map<String, Style> STYLES = new HashMap<>();
    public static final List<Held> HELD = new ArrayList<>();
    public static final List<Treat> TREATS = new ArrayList<>();
    public static final List<Simple> HAIR = new ArrayList<>();
    public static final List<Simple> CUSHIONS = new ArrayList<>();
    public static final List<Simple> MISC = new ArrayList<>();
    public static final Map<String, Cloth> CLOTH = new HashMap<>();

    public static void load() {
        try (var in = ClothesData.class.getResourceAsStream("/clothes.json")) {
            Root r = new Gson().fromJson(new InputStreamReader(in), Root.class);
            CLOTHES.addAll(r.clothes);
            for (Style s : r.styles) STYLES.put(s.id, s);
            if (r.held != null) HELD.addAll(r.held);
            if (r.treats != null) TREATS.addAll(r.treats);
            if (r.hair != null) HAIR.addAll(r.hair);
            if (r.cushions != null) CUSHIONS.addAll(r.cushions);
            if (r.misc != null) MISC.addAll(r.misc);
            if (r.cloth != null) CLOTH.putAll(r.cloth);
        } catch (Exception e) {
            throw new RuntimeException("Impossible de lire clothes.json", e);
        }
    }
}
