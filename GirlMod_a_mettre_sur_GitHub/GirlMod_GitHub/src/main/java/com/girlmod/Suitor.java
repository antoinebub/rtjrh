package com.girlmod;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

/** État romantique d'un villageois (sauvegardé avec lui). */
public class Suitor {
    public static final int STRANGER = 0, FRIEND = 1, CRUSH = 2, CONFESSION = 3, DATING = 4, MARRIED = 5, CHILD = 9;

    public String name; public int persona, affection, stage;
    public String player;            // UUID de la joueuse concernée ("" = personne)
    public long stageDay, talkDay, giftDay, flirtDay, eventDay, babyDue, actDay;
    public int gifts, flirts, acts;   // acts = bits des activités déjà faites aujourd'hui

    public Suitor(String name, int persona, int affection, int stage, String player, long stageDay, long talkDay,
                  long giftDay, int gifts, long flirtDay, int flirts, long eventDay, long babyDue, long actDay, int acts) {
        this.name = name; this.persona = persona; this.affection = affection; this.stage = stage; this.player = player;
        this.stageDay = stageDay; this.talkDay = talkDay; this.giftDay = giftDay; this.gifts = gifts; this.flirtDay = flirtDay;
        this.flirts = flirts; this.eventDay = eventDay; this.babyDue = babyDue; this.actDay = actDay; this.acts = acts;
    }

    public static Suitor fresh(String name, int persona) {
        return new Suitor(name, persona, 0, STRANGER, "", 0, -1, -1, 0, -1, 0, -1, 0, -1, 0);
    }

    public static final Codec<Suitor> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.optionalFieldOf("name", "").forGetter(s -> s.name),
            Codec.INT.optionalFieldOf("persona", 0).forGetter(s -> s.persona),
            Codec.INT.optionalFieldOf("affection", 0).forGetter(s -> s.affection),
            Codec.INT.optionalFieldOf("stage", 0).forGetter(s -> s.stage),
            Codec.STRING.optionalFieldOf("player", "").forGetter(s -> s.player),
            Codec.LONG.optionalFieldOf("stageDay", 0L).forGetter(s -> s.stageDay),
            Codec.LONG.optionalFieldOf("talkDay", -1L).forGetter(s -> s.talkDay),
            Codec.LONG.optionalFieldOf("giftDay", -1L).forGetter(s -> s.giftDay),
            Codec.INT.optionalFieldOf("gifts", 0).forGetter(s -> s.gifts),
            Codec.LONG.optionalFieldOf("flirtDay", -1L).forGetter(s -> s.flirtDay),
            Codec.INT.optionalFieldOf("flirts", 0).forGetter(s -> s.flirts),
            Codec.LONG.optionalFieldOf("eventDay", -1L).forGetter(s -> s.eventDay),
            Codec.LONG.optionalFieldOf("babyDue", 0L).forGetter(s -> s.babyDue),
            Codec.LONG.optionalFieldOf("actDay", -1L).forGetter(s -> s.actDay),
            Codec.INT.optionalFieldOf("acts", 0).forGetter(s -> s.acts)
    ).apply(i, Suitor::new));
}
