# Ten generated five-card hands

The built-in image_gen tool generated each image independently. Read the upper-left card indices from left to right. The labels were visually checked before tablet scoring. A generated card can have an inaccurate central pip count. This set measures index reading on realistic generated scenes. Live camera captures are a separate test.

![Ten images, numbered from left to right across each row](preview.jpg)

## Answer key

| Image | Visible cards, left to right | Scene |
|---|---|---|
| [Photo 1](photo01.png) | 2♥ 6♣ J♦ 9♠ A♥ | oak kitchen table in soft morning daylight, nearly top-down |
| [Photo 2](photo02.png) | A♠ K♠ Q♠ J♠ 9♥ | green felt table in diffuse daylight, slight perspective |
| [Photo 3](photo03.png) | 7♣ 7♠ Q♥ 4♦ 2♣ | dark blue card mat under warm desk lamp |
| [Photo 4](photo04.png) | 3♦ 4♣ 5♥ 6♠ 7♦ | light birch dining table in window light, cards slightly staggered |
| [Photo 5](photo05.png) | 10♠ 3♥ K♦ 8♣ 6♥ | cream cotton cloth, gentle folds, shot from left at modest angle |
| [Photo 6](photo06.png) | Q♥ Q♦ Q♣ 5♠ 5♦ | rustic brown table, side light and long soft shadows |
| [Photo 7](photo07.png) | A♦ 9♦ 7♦ 4♦ 2♦ | teal felt under overhead room lighting |
| [Photo 8](photo08.png) | K♣ 2♠ 8♥ J♦ 10♣ | slate gray countertop with soft side reflection |
| [Photo 9](photo09.png) | 4♠ 4♥ 9♣ 9♦ A♣ | red velvet mat in indirect daylight with a slight camera roll |
| [Photo 10](photo10.png) | J♥ 8♠ 3♣ A♥ 6♦ | light maple table under cool ceiling light, mild perspective |

## Generation prompt

Generate one realistic landscape smartphone photograph for evaluating playing-card recognition. Exactly five conventional face-up French-suited playing cards, upright left to right in one horizontal row, filling most of the frame. All five rank and suit indices fully visible and sharp, correctly printed top left and inverted bottom right. Standard red hearts and diamonds, black clubs and spades, standard pips or court art. No other cards, writing, captions, watermark or graphics.

Each call ended with `Cards from left to right: {hand}. Scene: {scene}.` Substitute the hand and scene from its table row. The visible upper-left indices matched all ten requested hands.
