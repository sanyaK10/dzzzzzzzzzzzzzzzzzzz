import logging
import os

from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes
)

load_dotenv()

TOKEN = os.getenv("TOKEN")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

class TicTacToe:

    def __init__(self, symbol):
        self.board = [" " for _ in range(9)]
        self.user = symbol
        self.bot = "O" if symbol == "X" else "X"

    def winner(self, symbol):
        wins = [
            [0, 1, 2],
            [3, 4, 5],
            [6, 7, 8],
            [0, 3, 6],
            [1, 4, 7],
            [2, 5, 8],
            [0, 4, 8],
            [2, 4, 6]
        ]

        for combo in wins:
            if all(self.board[i] == symbol for i in combo):
                return True

        return False

    def full(self):
        return " " not in self.board

    def free_moves(self):
        return [i for i in range(9) if self.board[i] == " "]

    def move(self, pos, symbol):
        if self.board[pos] == " ":
            self.board[pos] = symbol
            return True
        return False

    def text(self):
        return f"""
*Поле:*

{self.board[0]} | {self.board[1]} | {self.board[2]}
---------
{self.board[3]} | {self.board[4]} | {self.board[5]}
---------
{self.board[6]} | {self.board[7]} | {self.board[8]}

Ви: *{self.user}*
Бот: *{self.bot}*
"""

    def minimax(self, is_bot):
        if self.winner(self.bot):
            return 1

        if self.winner(self.user):
            return -1

        if self.full():
            return 0

        if is_bot:
            best = -100

            for move in self.free_moves():
                self.board[move] = self.bot
                score = self.minimax(False)
                self.board[move] = " "
                best = max(best, score)

            return best

        else:
            best = 100

            for move in self.free_moves():
                self.board[move] = self.user
                score = self.minimax(True)
                self.board[move] = " "
                best = min(best, score)

            return best

    def best_move(self):
        best_score = -100
        best_move = 0

        for move in self.free_moves():
            self.board[move] = self.bot
            score = self.minimax(False)
            self.board[move] = " "

            if score > best_score:
                best_score = score
                best_move = move

        return best_move


def keyboard(game):
    buttons = []

    for i in range(9):
        text = game.board[i]

        if text == " ":
            text = " "

        buttons.append(
            InlineKeyboardButton(
                text=text,
                callback_data=f"move_{i}"
            )
        )

    return InlineKeyboardMarkup([
        buttons[0:3],
        buttons[3:6],
        buttons[6:9],
        [InlineKeyboardButton(text="Нова гра", callback_data="new")]
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    kb = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("X", callback_data="symbol_X"),
            InlineKeyboardButton("O", callback_data="symbol_O")
        ]
    ])

    await update.message.reply_text(
        "*Хрестики-нулики*\n\nОберіть символ:",
        reply_markup=kb,
        parse_mode=ParseMode.MARKDOWN
    )


async def choose_symbol(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query
    await query.answer()

    symbol = query.data.split("_")[1]

    game = TicTacToe(symbol)
    context.user_data["game"] = game

    if game.user == "O":
        bot_move = game.best_move()
        game.move(bot_move, game.bot)

    await query.edit_message_text(
        game.text() + "\n*Ваш хід*",
        reply_markup=keyboard(game),
        parse_mode=ParseMode.MARKDOWN
    )


async def moves(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query
    await query.answer()

    game = context.user_data.get("game")

    move = int(query.data.split("_")[1])

    if not game.move(move, game.user):
        await query.answer("Клітинка зайнята")
        return

    if game.winner(game.user):

        await query.edit_message_text(
            game.text() + "\n*Ви виграли!*",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Нова гра", callback_data="new")]
            ]),
            parse_mode=ParseMode.MARKDOWN
        )

        return

    if game.full():

        await query.edit_message_text(
            game.text() + "\n*Нічия!*",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Нова гра", callback_data="new")]
            ]),
            parse_mode=ParseMode.MARKDOWN
        )

        return

    bot_move = game.best_move()
    game.move(bot_move, game.bot)

    if game.winner(game.bot):

        await query.edit_message_text(
            game.text() + "\n*Бот виграв!*",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Нова гра", callback_data="new")]
            ]),
            parse_mode=ParseMode.MARKDOWN
        )

        return

    if game.full():

        await query.edit_message_text(
            game.text() + "\n*Нічия!*",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("Нова гра", callback_data="new")]
            ]),
            parse_mode=ParseMode.MARKDOWN
        )

        return

    await query.edit_message_text(
        game.text() + "\n*Ваш хід*",
        reply_markup=keyboard(game),
        parse_mode=ParseMode.MARKDOWN
    )


async def new_game(update: Update, context: ContextTypes.DEFAULT_TYPE):

    query = update.callback_query
    await query.answer()

    kb = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("X", callback_data="symbol_X"),
            InlineKeyboardButton("O", callback_data="symbol_O")
        ]
    ])

    await query.edit_message_text(
        "Оберіть символ:",
        reply_markup=kb
    )


def main():

    if TOKEN is None:
        print("TOKEN not found")
        return

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(choose_symbol, pattern="^symbol_"))
    app.add_handler(CallbackQueryHandler(moves, pattern="^move_"))
    app.add_handler(CallbackQueryHandler(new_game, pattern="^new$"))

    print("Bot started")

    app.run_polling()


if __name__ == "__main__":
    main()
