package com.girlmod;

import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.entity.attribute.EntityAttributeInstance;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;

/** Taille du personnage (attribut "scale", visible par tous) et auras de particules. */
public final class CosmeticsHandler {
    private CosmeticsHandler() {}

    public static final double[] SIZES = {0.80, 0.90, 0.95, 1.00, 1.05, 1.10, 1.20};
    public static final int DEFAULT_SIZE = 3;
    /** Index 0 = aucune aura. */
    public static final ParticleEffect[] AURAS = {
            null, ParticleTypes.HEART, ParticleTypes.CHERRY_LEAVES, ParticleTypes.END_ROD, ParticleTypes.NOTE,
            ParticleTypes.ENCHANT, ParticleTypes.HAPPY_VILLAGER, ParticleTypes.SNOWFLAKE, ParticleTypes.FLAME};

    public static int sizeIndex(ServerPlayerEntity p) {
        return Math.max(0, Math.min(SIZES.length - 1, p.getAttachedOrElse(ModAttachments.SIZE, DEFAULT_SIZE)));
    }
    public static int auraIndex(ServerPlayerEntity p) {
        return Math.max(0, Math.min(AURAS.length - 1, p.getAttachedOrElse(ModAttachments.AURA, 0)));
    }

    /** Applique la taille choisie (seulement si le joueur en a choisi une). */
    public static void applySize(ServerPlayerEntity p) {
        if (!p.hasAttached(ModAttachments.SIZE)) return;
        EntityAttributeInstance inst = p.getAttributeInstance(EntityAttributes.SCALE);
        double want = SIZES[sizeIndex(p)];
        if (inst != null && Math.abs(inst.getBaseValue() - want) > 1e-3) inst.setBaseValue(want);
    }

    public static void init() {
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            int t = server.getTicks();
            if (t % 6 != 0) return;
            for (ServerWorld w : server.getWorlds()) {
                for (ServerPlayerEntity p : w.getPlayers()) {
                    if (t % 24 == 0) applySize(p);
                    int a = auraIndex(p);
                    if (a > 0 && !p.isSpectator() && AURAS[a] != null) {
                        w.spawnParticles(AURAS[a], p.getX(), p.getY() + p.getHeight() * 0.6, p.getZ(),
                                2, 0.35, 0.45, 0.35, 0.01);
                    }
                }
            }
        });
    }
}
