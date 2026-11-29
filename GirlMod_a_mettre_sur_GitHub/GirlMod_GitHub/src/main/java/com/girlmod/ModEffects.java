package com.girlmod;

import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.attribute.EntityAttributeModifier.Operation;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.effect.StatusEffect;
import net.minecraft.entity.effect.StatusEffectCategory;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.entry.RegistryEntry;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;

/** 5 effets personnalisés. Les attributs sont multipliés automatiquement par (niveau + 1). */
public class ModEffects {
    private static Identifier id(String n) { return Identifier.of(GirlMod.MOD_ID, n); }

    private static class BloomEffect extends StatusEffect {
        BloomEffect() { super(StatusEffectCategory.BENEFICIAL, 0x82E66E); }
        @Override public boolean canApplyUpdateEffect(int duration, int amplifier) { return duration % 40 == 0; }
        @Override public boolean applyUpdateEffect(ServerWorld world, LivingEntity entity, int amplifier) {
            if (entity.getHealth() < entity.getMaxHealth()) entity.heal(1.0f + amplifier);
            return true;
        }
    }

    private static RegistryEntry<StatusEffect> reg(String name, StatusEffect e) {
        return Registry.registerReference(Registries.STATUS_EFFECT, id(name), e);
    }

    public static RegistryEntry<StatusEffect> GRACE, CHARM, FAIRY_VIGOR, LIGHTNESS, BLOOM, COMFORT;

    public static void init() {
        GRACE = reg("grace", new StatusEffect(StatusEffectCategory.BENEFICIAL, 0xFFB6E3) {}
            .addAttributeModifier(EntityAttributes.MOVEMENT_SPEED, id("grace_speed"), 0.10, Operation.ADD_MULTIPLIED_TOTAL)
            .addAttributeModifier(EntityAttributes.STEP_HEIGHT, id("grace_step"), 0.25, Operation.ADD_VALUE));
        CHARM = reg("charm", new StatusEffect(StatusEffectCategory.BENEFICIAL, 0xFF5A96) {}
            .addAttributeModifier(EntityAttributes.LUCK, id("charm_luck"), 1.0, Operation.ADD_VALUE));
        FAIRY_VIGOR = reg("fairy_vigor", new StatusEffect(StatusEffectCategory.BENEFICIAL, 0x96E6FF) {}
            .addAttributeModifier(EntityAttributes.MAX_HEALTH, id("fairy_health"), 2.0, Operation.ADD_VALUE));
        LIGHTNESS = reg("lightness", new StatusEffect(StatusEffectCategory.BENEFICIAL, 0xE6E6FF) {}
            .addAttributeModifier(EntityAttributes.GRAVITY, id("light_gravity"), -0.15, Operation.ADD_MULTIPLIED_TOTAL)
            .addAttributeModifier(EntityAttributes.SAFE_FALL_DISTANCE, id("light_fall"), 2.0, Operation.ADD_VALUE));
        BLOOM = reg("bloom", new BloomEffect());
        // Réconfort : marqueur qui calme les crampes et les maluses de grossesse
        COMFORT = reg("comfort", new StatusEffect(StatusEffectCategory.BENEFICIAL, 0xFFC8DC) {});
    }
}
