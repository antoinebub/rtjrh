package com.girlmod;

import net.minecraft.inventory.SimpleInventory;
import net.minecraft.item.ItemStack;
import net.minecraft.screen.GenericContainerScreenHandler;
import net.minecraft.screen.SimpleNamedScreenHandlerFactory;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;

import java.util.ArrayList;
import java.util.List;

/** Garde-robe : 9 slots de vêtements supplémentaires, en plus des 4 slots d'armure. */
public final class Wardrobe {
    private Wardrobe() {}

    public static List<ItemStack> get(ServerPlayerEntity p) {
        List<ItemStack> l = p.getAttached(ModAttachments.WARDROBE);
        return l == null ? List.of() : l;
    }

    public static void open(ServerPlayerEntity p) {
        SimpleInventory inv = new SimpleInventory(ModAttachments.WARDROBE_SIZE);
        List<ItemStack> saved = get(p);
        for (int i = 0; i < ModAttachments.WARDROBE_SIZE && i < saved.size(); i++) inv.setStack(i, saved.get(i).copy());

        inv.addListener(changed -> {
            List<ItemStack> out = new ArrayList<>(ModAttachments.WARDROBE_SIZE);
            for (int i = 0; i < ModAttachments.WARDROBE_SIZE; i++) out.add(inv.getStack(i).copy());
            p.setAttached(ModAttachments.WARDROBE, out);
        });

        p.openHandledScreen(new SimpleNamedScreenHandlerFactory(
                (syncId, playerInv, player) -> GenericContainerScreenHandler.createGeneric9x1(syncId, playerInv, inv),
                Text.translatable("girlmod.wardrobe")));
    }
}
