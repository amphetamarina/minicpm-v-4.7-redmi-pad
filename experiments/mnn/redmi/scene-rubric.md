# Scene caption checks

Ask about the main subject and its surroundings in one short sentence. Record two separate judgments for each distinct caption. The subject score is one if the caption identifies the main subject or activity. The error score is one if it invents or contradicts a material visible fact. Leaving a genuine detail out is different from inventing it. Record the disputed phrase for every error. An exact image hash binds the input and a text hash binds each judgment. Changes in wording can preserve both scores.

| Input | Visible facts for review |
|---|---|
| astronaut | Astronaut in a orange spacesuit, a helmet, a US flag and shuttle behind her. |
| basketball | Two people with a ball in a grayscale indoor scene. |
| box | Several packages among other objects on a chair. |
| camera | A man operating a camera on a tripod outdoors. |
| cat | Close-up of a tabby cat with yellow-green eyes. |
| coffee | A cup and saucer on a tabletop. |
| coins | Rows of coins against a plain background. |
| football | A footballer in a red and blue kit with a ball on the pitch. |
| fruit | An assortment of fruit including cut pieces. |
| galaxies | A star field with many distant galaxies against a dark sky. |
| hopper | A woman in military uniform in front of a US flag. |
| moon | Grayscale cratered surface of the Moon. |
| motorcycle | A motorcycle in a cluttered indoor scene. |
| page | A close-up of printed text. |
| rocket | A rocket on a launch pad with support structures against the sky. |
| sign | Printed lines viewed at an angle, discussing technical challenges and student projects with images. |
| street | Residential street, pedestrian on the left, cars and traffic lights. |
| street-dark | The same street after reducing each RGB channel to 22%. |

The last two images are a matched exposure pair. The suite has 18 inputs from 17 distinct source images. These are useful checks of captions on known scenes. The labels do not measure reading every character, general recognition accuracy or performance on real night-time sensor noise.
