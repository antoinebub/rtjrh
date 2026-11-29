package com.girlmod;

import net.minecraft.component.DataComponentTypes;
import net.minecraft.component.type.LoreComponent;
import net.minecraft.entity.passive.VillagerEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.entity.player.PlayerInventory;
import net.minecraft.inventory.Inventory;
import net.minecraft.inventory.SimpleInventory;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.screen.ScreenHandler;
import net.minecraft.screen.ScreenHandlerType;
import net.minecraft.screen.SimpleNamedScreenHandlerFactory;
import net.minecraft.screen.slot.Slot;
import net.minecraft.screen.slot.SlotActionType;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;

import java.util.ArrayList;
import java.util.List;

/** Menu de conversation avec un prétendant (coffre piloté par le serveur, aucun code client). */
public final class SuitorMenu {
    private SuitorMenu() {}

    private static final String[] STAGES = {"Inconnu", "Ami", "Craque pour toi", "Veut te parler", "En couple", "Marié", ""};

    public static void open(ServerPlayerEntity p, ServerWorld w, VillagerEntity v) {
        Suitor s = RomanceManager.ensure(v);
        if (s == null) return;
        p.openHandledScreen(new SimpleNamedScreenHandlerFactory(
                (syncId, inv, pl) -> new Handler(syncId, inv, p, w, v), Text.literal(s.name + " — " + Personas.LABELS[s.persona])));
    }

    private static class ButtonSlot extends Slot {
        ButtonSlot(Inventory inv, int index, int x, int y) { super(inv, index, x, y); }
        @Override public boolean canInsert(ItemStack stack) { return false; }
        @Override public boolean canTakeItems(PlayerEntity player) { return false; }
    }

    private static ItemStack icon(Item item, String name, boolean glint, String... lore) {
        ItemStack st = new ItemStack(item);
        st.set(DataComponentTypes.CUSTOM_NAME, Text.literal(name).styled(s -> s.withItalic(false).withColor(Formatting.LIGHT_PURPLE)));
        if (lore.length > 0) {
            List<Text> l = new ArrayList<>();
            for (String t : lore) l.add(Text.literal(t).styled(s -> s.withItalic(false).withColor(Formatting.GRAY)));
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

    private static class Handler extends ScreenHandler {
        private static final int ROWS = 6, MENU_SLOTS = ROWS * 9;
        private final ServerPlayerEntity owner; private final ServerWorld world; private final VillagerEntity npc;
        private final SimpleInventory menu = new SimpleInventory(MENU_SLOTS);
        private boolean answering, confirmBreakup;

        Handler(int syncId, PlayerInventory playerInv, ServerPlayerEntity owner, ServerWorld world, VillagerEntity npc) {
            super(ScreenHandlerType.GENERIC_9X6, syncId);
            this.owner = owner; this.world = world; this.npc = npc;
            for (int r = 0; r < ROWS; r++) for (int c = 0; c < 9; c++) addSlot(new ButtonSlot(menu, c + r * 9, 8 + c * 18, 18 + r * 18));
            int off = (ROWS - 4) * 18;
            for (int r = 0; r < 3; r++) for (int c = 0; c < 9; c++) addSlot(new Slot(playerInv, c + r * 9 + 9, 8 + c * 18, 103 + r * 18 + off));
            for (int c = 0; c < 9; c++) addSlot(new Slot(playerInv, c, 8 + c * 18, 161 + off));
            refresh();
        }

        private Suitor s() { return RomanceManager.ensure(npc); }

        private void refresh() {
            Suitor s = s();
            for (int i = 0; i < MENU_SLOTS; i++) menu.setStack(i, pane());
            if (s == null) return;
            int hearts = Math.max(0, Math.min(5, s.affection / 20));
            String bar = "♥".repeat(hearts) + "♡".repeat(5 - hearts);
            menu.setStack(4, icon(Items.PAPER, s.name + " — " + Personas.LABELS[s.persona], false,
                    STAGES[Math.min(s.stage, 5)], bar + "  (" + s.affection + "/100)"));
            menu.setStack(49, icon(Items.ARROW, "Fermer", false));
            if (answering) {
                menu.setStack(20, icon(Items.LIME_DYE, "Accepter ♥", true, "Vous sortirez ensemble."));
                menu.setStack(24, icon(Items.RED_DYE, "Refuser gentiment", false, "Il restera ton ami."));
                menu.setStack(31, icon(Items.ARROW, "Retour", false));
                return;
            }
            menu.setStack(10, icon(Items.BOOK, "Discuter", false, "+3 affection (une fois par jour)"));
            menu.setStack(11, icon(Items.POPPY, "Offrir un cadeau", false, "Tiens l'objet en main.", "Ses goûts dépendent de sa personnalité."));
            menu.setStack(12, icon(Items.PINK_PETALS, "Flirter", false, s.stage >= Suitor.FRIEND ? "Chance selon l'affection." : "Pas encore... apprenez à vous connaître."));
            menu.setStack(13, icon(Items.CHERRY_LEAVES, "Bisou sur la joue", false, s.stage >= Suitor.CRUSH ? "Un geste tendre." : "Il faut qu'il ait un faible pour toi."));
            if (s.stage == Suitor.CONFESSION) menu.setStack(14, icon(Items.NETHER_STAR, "Répondre à sa déclaration", true, Personas.CONFESS[s.persona]));
            if (s.stage >= Suitor.DATING) {
                menu.setStack(19, icon(Items.RED_DYE, "Câlin", false, "Régénération + Réconfort."));
                menu.setStack(20, icon(Items.GLOW_BERRIES, "Baiser", false, "Charme pendant 3 minutes."));
                menu.setStack(21, icon(Items.NOTE_BLOCK, "Danse lente", false, "Grâce pendant 2 minutes."));
                menu.setStack(22, icon(Items.ENDER_EYE, "Regarder les étoiles", false, "La nuit seulement. Chance."));
                menu.setStack(23, icon(Items.BREAD, "Pique-nique", false, "Tiens de la nourriture en main."));
                menu.setStack(24, icon(Items.JUKEBOX, "Sérénade", false, "Il chante pour toi."));
                menu.setStack(25, icon(Items.CLOCK, "Rendez-vous", false, "Grâce et Charme (une fois par jour)."));
                menu.setStack(46, icon(Items.BARRIER, confirmBreakup ? "Confirmer la rupture ?" : "Rompre", confirmBreakup, "Cliquer deux fois pour confirmer."));
            }
            if (s.stage == Suitor.DATING) menu.setStack(28, icon(ModItems.RING, "Demander en mariage", false, "Bague en main, affection 90, 3 jours de couple."));
            if (s.stage == Suitor.MARRIED) menu.setStack(28, icon(Items.EGG, "Avoir un bébé", false, "Début d'une grossesse de 9 jours.", "Maximum 3 enfants. /malus off si tu préfères sans maluses."));
        }

        @Override
        public void onSlotClick(int slotIndex, int button, SlotActionType actionType, PlayerEntity player) {
            if (slotIndex >= 0 && slotIndex < MENU_SLOTS) {
                if (actionType != SlotActionType.QUICK_CRAFT) handle(slotIndex);
                return;
            }
            super.onSlotClick(slotIndex, button, actionType, player);
        }

        private void handle(int slot) {
            Suitor s = s();
            if (s == null) return;
            if (slot == 49) { owner.closeHandledScreen(); return; }
            if (answering) {
                if (slot == 20) { RomanceManager.answer(world, owner, npc, s, true); answering = false; }
                else if (slot == 24) { RomanceManager.answer(world, owner, npc, s, false); answering = false; }
                else if (slot == 31) answering = false;
                else return;
            } else {
                if (slot != 46) confirmBreakup = false;
                boolean couple = s.stage >= Suitor.DATING;
                switch (slot) {
                    case 10 -> RomanceManager.talk(world, owner, npc, s);
                    case 11 -> RomanceManager.gift(world, owner, npc, s);
                    case 12 -> RomanceManager.flirt(world, owner, npc, s);
                    case 13 -> RomanceManager.cheek(world, owner, npc, s);
                    case 14 -> { if (s.stage == Suitor.CONFESSION) answering = true; }
                    case 19 -> { if (couple) RomanceManager.hug(world, owner, npc, s); }
                    case 20 -> { if (couple) RomanceManager.kiss(world, owner, npc, s); }
                    case 21 -> { if (couple) RomanceManager.dance(world, owner, npc, s); }
                    case 22 -> { if (couple) RomanceManager.stars(world, owner, npc, s); }
                    case 23 -> { if (couple) RomanceManager.picnic(world, owner, npc, s); }
                    case 24 -> { if (couple) RomanceManager.serenade(world, owner, npc, s); }
                    case 25 -> { if (couple) RomanceManager.date(world, owner, npc, s); }
                    case 28 -> {
                        if (s.stage == Suitor.DATING) RomanceManager.propose(world, owner, npc, s);
                        else if (s.stage == Suitor.MARRIED) RomanceManager.askBaby(world, owner, npc, s);
                    }
                    case 46 -> {
                        if (couple) {
                            if (confirmBreakup) { RomanceManager.breakup(world, owner, npc, s); confirmBreakup = false; }
                            else confirmBreakup = true;
                        }
                    }
                    default -> { return; }
                }
            }
            refresh();
            sendContentUpdates();
        }

        @Override public ItemStack quickMove(PlayerEntity player, int slot) { return ItemStack.EMPTY; }
        @Override public boolean canUse(PlayerEntity player) { return npc.isAlive() && player.squaredDistanceTo(npc) < 100; }
    }
}
