package com.girlmod;

import com.mojang.serialization.Codec;
import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.minecraft.item.ItemStack;
import net.minecraft.util.Identifier;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/** Données sauvegardées sur le joueur (conservées à la mort). */
public class ModAttachments {
    public static final int WARDROBE_SIZE = 9;

    public static final AttachmentType<List<ItemStack>> WARDROBE = AttachmentRegistry.create(
            Identifier.of(GirlMod.MOD_ID, "wardrobe"),
            builder -> builder
                    .persistent(ItemStack.OPTIONAL_CODEC.listOf())
                    .copyOnDeath()
                    .initializer(() -> new ArrayList<>(Collections.nCopies(WARDROBE_SIZE, ItemStack.EMPTY))));

    /** Index de taille (voir CosmeticsHandler.SIZES). */
    public static final AttachmentType<Integer> SIZE = AttachmentRegistry.create(
            Identifier.of(GirlMod.MOD_ID, "size"),
            builder -> builder.persistent(Codec.INT).copyOnDeath());

    /** Index d'aura de particules (voir CosmeticsHandler.AURAS). */
    public static final AttachmentType<Integer> AURA = AttachmentRegistry.create(
            Identifier.of(GirlMod.MOD_ID, "aura"),
            builder -> builder.persistent(Codec.INT).copyOnDeath());

    /** État romantique d'un villageois (attaché à l'entité). */
    public static final AttachmentType<Suitor> SUITOR = AttachmentRegistry.create(
            Identifier.of(GirlMod.MOD_ID, "suitor"),
            builder -> builder.persistent(Suitor.CODEC));

    /** UUID du villageois avec qui la joueuse est en couple ("" = personne). */
    public static final AttachmentType<String> PARTNER = AttachmentRegistry.create(
            Identifier.of(GirlMod.MOD_ID, "partner"),
            builder -> builder.persistent(Codec.STRING).copyOnDeath());

    public static final AttachmentType<Integer> KIDS = AttachmentRegistry.create(
            Identifier.of(GirlMod.MOD_ID, "kids"),
            builder -> builder.persistent(Codec.INT).copyOnDeath());

    public static final AttachmentType<Boolean> INTRO = AttachmentRegistry.create(
            Identifier.of(GirlMod.MOD_ID, "intro"),
            builder -> builder.persistent(Codec.BOOL).copyOnDeath());

    /** Jour (monde) du début du dernier cycle. */
    public static final AttachmentType<Long> CYCLE_START = AttachmentRegistry.create(
            Identifier.of(GirlMod.MOD_ID, "cycle_start"), builder -> builder.persistent(Codec.LONG).copyOnDeath());
    /** Jour de début de grossesse (absent = pas enceinte). */
    public static final AttachmentType<Long> PREGNANCY_START = AttachmentRegistry.create(
            Identifier.of(GirlMod.MOD_ID, "pregnancy_start"), builder -> builder.persistent(Codec.LONG).copyOnDeath());
    public static final AttachmentType<String> CRAVING = AttachmentRegistry.create(
            Identifier.of(GirlMod.MOD_ID, "craving"), builder -> builder.persistent(Codec.STRING).copyOnDeath());
    /** true = tous les maluses (règles, grossesse) sont désactivés. */
    public static final AttachmentType<Boolean> NO_MALUS = AttachmentRegistry.create(
            Identifier.of(GirlMod.MOD_ID, "no_malus"), builder -> builder.persistent(Codec.BOOL).copyOnDeath());
    public static final AttachmentType<Long> NOTICE_DAY = AttachmentRegistry.create(
            Identifier.of(GirlMod.MOD_ID, "notice_day"), builder -> builder.persistent(Codec.LONG).copyOnDeath());

    /** true = pas de tissu animé pour ce joueur. */
    public static final AttachmentType<Boolean> NO_CLOTH = AttachmentRegistry.create(
            Identifier.of(GirlMod.MOD_ID, "no_cloth"), builder -> builder.persistent(Codec.BOOL).copyOnDeath());

    public static void init() {} // force le chargement de la classe
}
