package com.girlmod;

import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;
import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.Blocks;
import net.minecraft.component.DataComponentTypes;
import net.minecraft.component.type.ConsumableComponent;
import net.minecraft.component.type.ConsumableComponents;
import net.minecraft.component.type.EquippableComponent;
import net.minecraft.component.type.FoodComponent;
import net.minecraft.component.type.LoreComponent;
import net.minecraft.entity.EquipmentSlot;
import net.minecraft.entity.effect.StatusEffect;
import net.minecraft.entity.effect.StatusEffectInstance;
import net.minecraft.item.BlockItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.item.consume.ApplyEffectsConsumeEffect;
import net.minecraft.item.equipment.EquipmentAsset;
import net.minecraft.item.equipment.EquipmentAssetKeys;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.Identifier;
import net.minecraft.util.Rarity;

import java.util.*;

public class ModItems {
    public static final Map<Identifier, ClothesData.Clothing> BY_ITEM = new HashMap<>();
    public static final Map<Identifier, ClothesData.Held> HELD_BY_ITEM = new HashMap<>();
    public static final List<Item> ALL = new ArrayList<>();      // vêtements
    public static final List<Item> CUTE = new ArrayList<>();     // garde-robe, miroir, accessoires, gourmandises, coussins
    public static final List<Item> HAIR = new ArrayList<>();     // coiffures
    public static Item WARDROBE, MIRROR, RING;
    private static final String[] ROMAN = {"I", "II", "III", "IV", "V"};

    private static RegistryKey<Item> ikey(String id) { return RegistryKey.of(RegistryKeys.ITEM, Identifier.of(GirlMod.MOD_ID, id)); }

    private static EquipmentSlot slot(String s) {
        return switch (s) {
            case "head" -> EquipmentSlot.HEAD;
            case "chest" -> EquipmentSlot.CHEST;
            case "legs" -> EquipmentSlot.LEGS;
            default -> EquipmentSlot.FEET;
        };
    }

    private static Text effectLine(String effectId, int amp) {
        StatusEffect eff = Registries.STATUS_EFFECT.get(Identifier.of(effectId));
        return Text.translatable(eff.getTranslationKey()).append(" " + ROMAN[Math.min(amp, 4)])
                .styled(s -> s.withItalic(false).withColor(Formatting.BLUE));
    }
    private static Text effectLine(ClothesData.EffectSpec e) { return effectLine(e.id, e.amp); }

    private static List<Text> lore(ClothesData.Clothing c) {
        List<Text> l = new ArrayList<>();
        l.add(Text.translatable("girlmod.style." + c.style).styled(s -> s.withItalic(false).withColor(Formatting.LIGHT_PURPLE)));
        for (var e : c.effects) l.add(effectLine(e));
        ClothesData.Style st = ClothesData.STYLES.get(c.style);
        l.add(Text.translatable("girlmod.set_bonus", effectLine(st.set_bonus))
                .styled(s -> s.withItalic(false).withColor(Formatting.GOLD)));
        return l;
    }

    public static void init() {
        ClothesData.load();

        // --- garde-robe + miroir
        RegistryKey<Item> wkey = ikey("wardrobe");
        WARDROBE = Registry.register(Registries.ITEM, wkey,
                new WardrobeItem(new Item.Settings().registryKey(wkey).maxCount(1).rarity(Rarity.RARE)));
        RegistryKey<Item> mkey = ikey("mirror");
        MIRROR = Registry.register(Registries.ITEM, mkey,
                new MirrorItem(new Item.Settings().registryKey(mkey).maxCount(1).rarity(Rarity.RARE)));
        RegistryKey<Item> rkey = ikey("ring");
        RING = Registry.register(Registries.ITEM, rkey,
                new Item(new Item.Settings().registryKey(rkey).maxCount(1).rarity(Rarity.EPIC)
                        .component(DataComponentTypes.ENCHANTMENT_GLINT_OVERRIDE, true)));
        CUTE.add(MIRROR); CUTE.add(WARDROBE); CUTE.add(RING);

        // --- vêtements
        for (ClothesData.Clothing c : ClothesData.CLOTHES) {
            Identifier id = Identifier.of(GirlMod.MOD_ID, c.id);
            RegistryKey<Item> key = RegistryKey.of(RegistryKeys.ITEM, id);
            RegistryKey<EquipmentAsset> asset = RegistryKey.of(EquipmentAssetKeys.REGISTRY_KEY, Identifier.of(GirlMod.MOD_ID, c.asset));
            Item.Settings s = new Item.Settings()
                    .registryKey(key)
                    .maxCount(1)
                    .rarity(c.tier == 0 ? Rarity.COMMON : c.tier == 1 ? Rarity.RARE : Rarity.EPIC)
                    .component(DataComponentTypes.EQUIPPABLE, EquippableComponent.builder(slot(c.slot)).model(asset).build())
                    .component(DataComponentTypes.LORE, new LoreComponent(lore(c)));
            if (c.tier == 2) s.component(DataComponentTypes.ENCHANTMENT_GLINT_OVERRIDE, true);
            Item item = Registry.register(Registries.ITEM, key, new Item(s));
            BY_ITEM.put(id, c);
            ALL.add(item);
        }

        // --- coiffures (se portent sur la tête)
        for (ClothesData.Simple h : ClothesData.HAIR) {
            RegistryKey<Item> key = ikey(h.id);
            RegistryKey<EquipmentAsset> asset = RegistryKey.of(EquipmentAssetKeys.REGISTRY_KEY, Identifier.of(GirlMod.MOD_ID, h.id));
            Item.Settings s = new Item.Settings().registryKey(key).maxCount(1)
                    .component(DataComponentTypes.EQUIPPABLE, EquippableComponent.builder(EquipmentSlot.HEAD).model(asset).build())
                    .component(DataComponentTypes.LORE, new LoreComponent(List.of(
                            Text.translatable("girlmod.menu.hair_info").styled(st -> st.withItalic(false).withColor(Formatting.GRAY)))));
            HAIR.add(Registry.register(Registries.ITEM, key, new Item(s)));
        }

        // --- accessoires à tenir en main
        for (ClothesData.Held h : ClothesData.HELD) {
            RegistryKey<Item> key = ikey(h.id);
            List<Text> l = new ArrayList<>();
            l.add(Text.translatable("girlmod.held").styled(st -> st.withItalic(false).withColor(Formatting.DARK_GRAY)));
            for (var e : h.effects) l.add(effectLine(e));
            Item item = Registry.register(Registries.ITEM, key,
                    new Item(new Item.Settings().registryKey(key).maxCount(1).rarity(Rarity.UNCOMMON).component(DataComponentTypes.LORE, new LoreComponent(l))));
            HELD_BY_ITEM.put(Identifier.of(GirlMod.MOD_ID, h.id), h);
            CUTE.add(item);
        }

        // --- gourmandises et boissons
        for (ClothesData.Treat t : ClothesData.TREATS) {
            RegistryKey<Item> key = ikey(t.id);
            FoodComponent food = new FoodComponent.Builder().nutrition(t.nutrition).saturationModifier(t.saturation).alwaysEdible().build();
            ConsumableComponent.Builder cb = t.drink ? ConsumableComponents.drink() : ConsumableComponents.food();
            List<StatusEffectInstance> effs = new ArrayList<>();
            List<Text> l = new ArrayList<>();
            for (ClothesData.TreatEffect e : t.effects) {
                Registries.STATUS_EFFECT.getEntry(Identifier.of(e.id)).ifPresent(en -> effs.add(new StatusEffectInstance(en, e.seconds * 20, e.amp)));
                l.add(effectLine(e.id, e.amp).copy().append(Text.literal(String.format(" (%d:%02d)", e.seconds / 60, e.seconds % 60))));
            }
            if (!effs.isEmpty()) cb.consumeEffect(new ApplyEffectsConsumeEffect(effs));
            Item item = Registry.register(Registries.ITEM, key, new Item(new Item.Settings().registryKey(key)
                    .maxCount(t.drink ? 16 : 64).food(food, cb.build()).component(DataComponentTypes.LORE, new LoreComponent(l))));
            CUTE.add(item);
        }

        // --- objets divers (protections hygiéniques...)
        for (ClothesData.Simple m : ClothesData.MISC) {
            RegistryKey<Item> key = ikey(m.id);
            CUTE.add(Registry.register(Registries.ITEM, key, new Item(new Item.Settings().registryKey(key).maxCount(16)
                    .component(DataComponentTypes.LORE, new LoreComponent(List.of(
                            Text.literal("Utilisées automatiquement pendant tes règles.").styled(st -> st.withItalic(false).withColor(Formatting.GRAY))))))));
        }

        // --- coussins (blocs décoratifs)
        for (ClothesData.Simple c : ClothesData.CUSHIONS) {
            Identifier id = Identifier.of(GirlMod.MOD_ID, c.id);
            RegistryKey<Block> bkey = RegistryKey.of(RegistryKeys.BLOCK, id);
            Block block = Registry.register(Registries.BLOCK, bkey,
                    new Block(AbstractBlock.Settings.copy(Blocks.WHITE_WOOL).registryKey(bkey)));
            RegistryKey<Item> key = ikey(c.id);
            CUTE.add(Registry.register(Registries.ITEM, key,
                    new BlockItem(block, new Item.Settings().registryKey(key).useBlockPrefixedTranslationKey())));
        }

        // --- onglets créatifs
        Registry.register(Registries.ITEM_GROUP, Identifier.of(GirlMod.MOD_ID, "clothes"),
                FabricItemGroup.builder()
                        .displayName(Text.translatable("itemGroup.girlmod.clothes"))
                        .icon(() -> new ItemStack(ALL.get(0)))
                        .entries((ctx, entries) -> ALL.forEach(entries::add))
                        .build());
        Registry.register(Registries.ITEM_GROUP, Identifier.of(GirlMod.MOD_ID, "cute"),
                FabricItemGroup.builder()
                        .displayName(Text.translatable("itemGroup.girlmod.cute"))
                        .icon(() -> new ItemStack(MIRROR))
                        .entries((ctx, entries) -> CUTE.forEach(entries::add))
                        .build());
        Registry.register(Registries.ITEM_GROUP, Identifier.of(GirlMod.MOD_ID, "hair"),
                FabricItemGroup.builder()
                        .displayName(Text.translatable("itemGroup.girlmod.hair"))
                        .icon(() -> new ItemStack(HAIR.get(0)))
                        .entries((ctx, entries) -> HAIR.forEach(entries::add))
                        .build());
    }
}
