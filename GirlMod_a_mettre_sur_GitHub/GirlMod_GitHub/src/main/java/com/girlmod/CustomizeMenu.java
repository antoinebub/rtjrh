package com.girlmod;

import net.minecraft.component.DataComponentTypes;
import net.minecraft.component.type.LoreComponent;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.entity.player.PlayerInventory;
import net.minecraft.inventory.Inventory;
import net.minecraft.inventory.SimpleInventory;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.registry.Registries;
import net.minecraft.screen.ScreenHandler;
import net.minecraft.screen.ScreenHandlerType;
import net.minecraft.screen.SimpleNamedScreenHandlerFactory;
import net.minecraft.screen.slot.Slot;
import net.minecraft.screen.slot.SlotActionType;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.Identifier;

import java.util.ArrayList;
import java.util.List;

/**
 * Menu "Personnalisation" : un coffre piloté par le serveur (aucun code client nécessaire).
 * Taille, aura de particules, coiffures, raccourci vers la garde-robe.
 */
public final class CustomizeMenu {
    private CustomizeMenu() {}

    private enum Page { HOME, HAIR }

    private static final String[] HAIR_STYLES = {"long", "bob", "short", "ponytail", "twintails", "bun", "braid"};
    private static final Item[] HAIR_STYLE_ICONS = {Items.STRING, Items.SHEARS, Items.FEATHER, Items.LEAD, Items.SLIME_BALL, Items.HONEYCOMB, Items.VINE};
    private static final String[] HAIR_COLORS = {"black", "brown", "chestnut", "blond", "platinum", "red", "pink", "blue", "violet", "silver", "mint"};
    private static final Item[] HAIR_COLOR_ICONS = {Items.BLACK_DYE, Items.BROWN_DYE, Items.COCOA_BEANS, Items.YELLOW_DYE, Items.WHITE_DYE, Items.ORANGE_DYE,
            Items.PINK_DYE, Items.BLUE_DYE, Items.PURPLE_DYE, Items.LIGHT_GRAY_DYE, Items.LIME_DYE};
    private static final Item[] AURA_ICONS = {Items.BARRIER, Items.RED_DYE, Items.PINK_PETALS, Items.GLOWSTONE_DUST, Items.NOTE_BLOCK,
            Items.ENCHANTED_BOOK, Items.EMERALD, Items.SNOWBALL, Items.BLAZE_POWDER};

    public static void open(ServerPlayerEntity p) { open(p, Page.HOME, 0, 0); }

    private static void open(ServerPlayerEntity p, Page page, int hs, int hc) {
        p.openHandledScreen(new SimpleNamedScreenHandlerFactory(
                (syncId, inv, pl) -> new Handler(syncId, inv, p, page, hs, hc),
                Text.translatable("girlmod.menu.title")));
    }

    /** Case "bouton" : on ne peut ni y poser ni en retirer d'objet. */
    private static class ButtonSlot extends Slot {
        ButtonSlot(Inventory inv, int index, int x, int y) { super(inv, index, x, y); }
        @Override public boolean canInsert(ItemStack stack) { return false; }
        @Override public boolean canTakeItems(PlayerEntity player) { return false; }
    }

    private static ItemStack icon(Item item, Text name, boolean glint, Text... lore) {
        ItemStack st = new ItemStack(item);
        st.set(DataComponentTypes.CUSTOM_NAME, name.copy().styled(s -> s.withItalic(false).withColor(Formatting.LIGHT_PURPLE)));
        if (lore.length > 0) {
            List<Text> l = new ArrayList<>();
            for (Text t : lore) l.add(t.copy().styled(s -> s.withItalic(false).withColor(Formatting.GRAY)));
            st.set(DataComponentTypes.LORE, new LoreComponent(l));
        }
        if (glint) st.set(DataComponentTypes.ENCHANTMENT_GLINT_OVERRIDE, true);
        return st;
    }

    private static ItemStack pane() {
        ItemStack st = new ItemStack(Items.PINK_STAINED_GLASS_PANE);
        st.set(DataComponentTypes.CUSTOM_NAME, Text.literal(" "));
        return st;
    }

    private static int cycle(int i, int n, int dir) { return ((i + dir) % n + n) % n; }

    private static class Handler extends ScreenHandler {
        private static final int ROWS = 6, MENU_SLOTS = ROWS * 9;
        private final ServerPlayerEntity owner;
        private final SimpleInventory menu = new SimpleInventory(MENU_SLOTS);
        private Page page;
        private int hs, hc;

        Handler(int syncId, PlayerInventory playerInv, ServerPlayerEntity owner, Page page, int hs, int hc) {
            super(ScreenHandlerType.GENERIC_9X6, syncId);
            this.owner = owner; this.page = page; this.hs = hs; this.hc = hc;
            for (int r = 0; r < ROWS; r++) for (int c = 0; c < 9; c++) addSlot(new ButtonSlot(menu, c + r * 9, 8 + c * 18, 18 + r * 18));
            int off = (ROWS - 4) * 18;
            for (int r = 0; r < 3; r++) for (int c = 0; c < 9; c++) addSlot(new Slot(playerInv, c + r * 9 + 9, 8 + c * 18, 103 + r * 18 + off));
            for (int c = 0; c < 9; c++) addSlot(new Slot(playerInv, c, 8 + c * 18, 161 + off));
            refresh();
        }

        private void refresh() {
            for (int i = 0; i < MENU_SLOTS; i++) menu.setStack(i, pane());
            if (page == Page.HOME) {
                int si = CosmeticsHandler.sizeIndex(owner), ai = CosmeticsHandler.auraIndex(owner);
                String pct = Math.round(CosmeticsHandler.SIZES[si] * 100) + " %";
                menu.setStack(4, icon(Items.BOOK, Text.translatable("girlmod.menu.info"), false,
                        Text.translatable("girlmod.menu.info1"), Text.translatable("girlmod.menu.info2"), Text.translatable("girlmod.menu.info3")));
                menu.setStack(10, icon(Items.SPYGLASS, Text.translatable("girlmod.menu.size", pct), false,
                        Text.translatable("girlmod.menu.size_hint"), Text.translatable("girlmod.menu.left"), Text.translatable("girlmod.menu.right")));
                menu.setStack(12, icon(AURA_ICONS[ai], Text.translatable("girlmod.menu.aura", Text.translatable("girlmod.aura." + ai)), ai > 0,
                        Text.translatable("girlmod.menu.left"), Text.translatable("girlmod.menu.right")));
                menu.setStack(14, icon(Items.SHEARS, Text.translatable("girlmod.menu.hair"), false, Text.translatable("girlmod.menu.hair_hint")));
                menu.setStack(16, icon(Items.CHEST, Text.translatable("girlmod.menu.wardrobe"), false));
            } else {
                menu.setStack(4, icon(Items.PAPER, Text.translatable("girlmod.menu.hair"), false, Text.translatable("girlmod.menu.hair_hint")));
                for (int i = 0; i < HAIR_STYLES.length; i++)
                    menu.setStack(10 + i, icon(HAIR_STYLE_ICONS[i], Text.translatable("girlmod.hairstyle." + HAIR_STYLES[i]), i == hs));
                for (int i = 0; i < HAIR_COLORS.length; i++)
                    menu.setStack(colorSlot(i), icon(HAIR_COLOR_ICONS[i], Text.translatable("girlmod.haircolor." + HAIR_COLORS[i]), i == hc));
                Item hairItem = Registries.ITEM.get(Identifier.of(GirlMod.MOD_ID, "hair_" + HAIR_STYLES[hs] + "_" + HAIR_COLORS[hc]));
                ItemStack preview = new ItemStack(hairItem);
                preview.set(DataComponentTypes.LORE, new LoreComponent(List.of(
                        Text.translatable("girlmod.menu.take").styled(s -> s.withItalic(false).withColor(Formatting.GOLD)))));
                menu.setStack(40, preview);
                menu.setStack(45, icon(Items.ARROW, Text.translatable("girlmod.menu.back"), false));
            }
            menu.setStack(49, icon(Items.BARRIER, Text.translatable("girlmod.menu.close"), false));
        }

        private static int colorSlot(int i) { return i < 9 ? 18 + i : 30 + (i - 9); }

        @Override
        public void onSlotClick(int slotIndex, int button, SlotActionType actionType, PlayerEntity player) {
            if (slotIndex >= 0 && slotIndex < MENU_SLOTS) {
                if (actionType != SlotActionType.QUICK_CRAFT) handle(slotIndex, button);
                return;
            }
            super.onSlotClick(slotIndex, button, actionType, player);
        }

        private void handle(int slot, int button) {
            int dir = button == 1 ? -1 : 1;
            if (slot == 49) { owner.closeHandledScreen(); return; }
            if (page == Page.HOME) {
                switch (slot) {
                    case 10 -> {
                        owner.setAttached(ModAttachments.SIZE, cycle(CosmeticsHandler.sizeIndex(owner), CosmeticsHandler.SIZES.length, dir));
                        CosmeticsHandler.applySize(owner);
                    }
                    case 12 -> owner.setAttached(ModAttachments.AURA, cycle(CosmeticsHandler.auraIndex(owner), CosmeticsHandler.AURAS.length, dir));
                    case 14 -> { open(owner, Page.HAIR, hs, hc); return; }
                    case 16 -> { Wardrobe.open(owner); return; }
                    default -> { return; }
                }
            } else {
                if (slot >= 10 && slot < 10 + HAIR_STYLES.length) hs = slot - 10;
                else if (slot >= 18 && slot <= 26) hc = slot - 18;
                else if (slot == 30 || slot == 31) hc = 9 + (slot - 30);
                else if (slot == 40) {
                    Item it = Registries.ITEM.get(Identifier.of(GirlMod.MOD_ID, "hair_" + HAIR_STYLES[hs] + "_" + HAIR_COLORS[hc]));
                    owner.getInventory().offerOrDrop(new ItemStack(it));
                    return;
                }
                else if (slot == 45) { open(owner, Page.HOME, hs, hc); return; }
                else return;
            }
            refresh();
            sendContentUpdates();
        }

        @Override public ItemStack quickMove(PlayerEntity player, int slot) { return ItemStack.EMPTY; }
        @Override public boolean canUse(PlayerEntity player) { return true; }
    }
}
