package com.girlmod;

import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.entity.EquipmentSlot;
import net.minecraft.entity.effect.StatusEffect;
import net.minecraft.entity.effect.StatusEffectInstance;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.registry.entry.RegistryEntry;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.Identifier;

import java.util.*;

/**
 * Toutes les 2 s : lit les vêtements portés (4 slots d'armure + 9 slots de garde-robe) et les accessoires tenus en main,
 * applique leurs effets (niveau le plus haut par effet) et le bonus d'ensemble :
 * un style qui couvre tête + torse + jambes + pieds, peu importe dans quels slots.
 */
public class ClothesEffectsHandler {
    private static final EquipmentSlot[] SLOTS = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};
    private static final int DURATION = 300;

    public static void init() {
        ServerTickEvents.END_SERVER_TICK.register(server -> {
            if (server.getTicks() % 40 != 0) return;
            for (ServerPlayerEntity p : server.getPlayerManager().getPlayerList()) apply(p);
        });
    }

    private static void apply(ServerPlayerEntity p) {
        List<ItemStack> stacks = new ArrayList<>();
        for (EquipmentSlot s : SLOTS) stacks.add(p.getEquippedStack(s));
        stacks.addAll(Wardrobe.get(p));
        List<ItemStack> held = List.of(p.getMainHandStack(), p.getOffHandStack());

        Map<String, Integer> best = new HashMap<>();
        Map<String, Set<String>> slotsPerStyle = new HashMap<>();

        for (ItemStack st : stacks) {
            if (st.isEmpty()) continue;
            ClothesData.Clothing c = ModItems.BY_ITEM.get(Registries.ITEM.getId(st.getItem()));
            if (c == null) continue;
            for (var e : c.effects) best.merge(e.id, e.amp, Math::max);
            slotsPerStyle.computeIfAbsent(c.style, k -> new HashSet<>()).add(c.slot);
        }
        for (ItemStack st : held) {
            if (st.isEmpty()) continue;
            ClothesData.Held h = ModItems.HELD_BY_ITEM.get(Registries.ITEM.getId(st.getItem()));
            if (h != null) for (var e : h.effects) best.merge(e.id, e.amp, Math::max);
        }
        slotsPerStyle.forEach((style, covered) -> {
            if (covered.size() >= 4) {
                var b = ClothesData.STYLES.get(style).set_bonus;
                best.merge(b.id, b.amp, Math::max);
            }
        });

        best.forEach((id, amp) ->
            Registries.STATUS_EFFECT.getEntry(Identifier.of(id)).ifPresent((RegistryEntry<StatusEffect> e) ->
                p.addStatusEffect(new StatusEffectInstance(e, DURATION, amp, true, false, true))));
    }
}
