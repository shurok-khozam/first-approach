from tensorflow import keras
import numpy as np
import random

from collections import deque

from tensorflow.python.keras.saving.save import load_model


class DoubleDeepQNetwork():
    def __init__(self, env):
        self.env = env
        self.nS = self.env.INPUT_SHAPE[0] * self.env.INPUT_SHAPE[1]
        self.nA = self.env.OUTPUT_SHAPE
        self.gamma = 0.85
        self.epsilon = 1.0
        self.epsilon_min = 0.01
        self.epsilon_decay = 0.995 # 0.992 # 0.998  # 0.995
        self.learning_rate = 0.005  #   0.01
        # self.tau = 0.125 # TODO: Possible future improvement
        self.batch_size = 8
        self.memory_size = 2500
        self.memory = deque(maxlen=self.memory_size)
        self.update_target_each = 10 # steps

        # model is updated instantly
        # target_model updated after each batch
        self.model = self.build_model()
        self.model_target = self.build_model()
        self.update_target_from_model()  # Update weights
        self.loss = []
        self.episode_loss = []

    def build_model(self):
        model = keras.Sequential()
        model.add(keras.layers.Dense(self.nS, input_dim=self.nS, activation='relu'))  # [Input] -> Layer 1
        model.add(keras.layers.Dense(self.nS, activation='relu'))
        model.add(keras.layers.Dense(2*(self.nS + self.nA) + 2, activation='relu'))
        model.add(keras.layers.Dense(2*self.nS+2, activation='sigmoid'))
        model.add(keras.layers.Dense(self.nA, activation='linear'))  # Layer 3 -> [output]
        #   Size has to match the output (different actions)
        #   Linear activation on the last layer
        model.compile(loss='mean_squared_error',  # Loss function: Mean Squared Error
                      optimizer=keras.optimizers.Adam( lr=self.learning_rate))  # Optimizer: Adam (Feel free to check other options)
        return model

    def update_target_from_model(self):
        # Update the target model from the base model
        self.model_target.set_weights(self.model.get_weights())
        print(f'<------> Target Model Updated')

    def action(self, state):
        print('<--------------------------------------------------------->\n\n')
        # return self.nA - 1 # TODO: Testing purposes only, take no action
        if np.random.rand() <= self.epsilon:
            action = random.randrange(self.nA)  # Explore
            print(f'<------> Taking action randomly: {action}')
            return action
        action_vals = self.model.predict(np.reshape(state, [1, self.nS]))  # Exploit: Use the NN to predict the correct action from this state
        #  action_vals [0] ==> because the output shape is (1, 9) meaning one line and 12 column
        #   so to get the probabilities of taking each of the 9 actions we use the first line (index 0)
        action = np.argmax(action_vals[0])
        print(f'<------> Taking action with predict: {action}')
        return action

    def test_action(self, state):  # Exploit
        action_vals = self.model.predict(np.reshape(state, [1, self.nS]))
        return np.argmax(action_vals[0])

    def store(self, state, action, reward, nstate, done):
        # Store the experience in memory
        self.memory.append((state, action, reward, nstate, done))

    def experience_replay(self, batch_size):
        # Execute the experience replay
        # each element of memory is cur_state, action, reward, new_state, done(after each step)
        minibatch = random.sample(self.memory, batch_size)  # Randomly sample from memory

        # Convert to numpy for speed by vectorization
        x = []
        y = []
        minibatch_array = np.array(minibatch)
        st = np.zeros((0, self.nS))  # States
        nst = np.zeros((0, self.nS))  # Next States
        for i in range(len(minibatch_array)):  # Creating the state and next state np arrays
            st = np.append(st, minibatch_array[i, 0].reshape(1, self.nS), axis=0)
            nst = np.append(nst, minibatch_array[i, 3].reshape(1, self.nS), axis=0)
        st_predict = self.model.predict(st)  # Here is the speedup! I can predict on the ENTIRE batch
        nst_predict = self.model.predict(nst)
        nst_predict_target = self.model_target.predict(nst)  # Predict from the TARGET
        index = 0
        for state, action, reward, nstate, done in minibatch:
            x.append(state)
            # Predict from state
            nst_action_predict_target = nst_predict_target[index]
            nst_action_predict_model = nst_predict[index]
            if done == True:  # Terminal: Just assign reward much like {* (not done) - QB[state][action]}
                target = reward
            else:  # Non terminal
                print(f"<------> reward: {reward} and future reward: {nst_action_predict_target[np.argmax(nst_action_predict_model)]}")
                target = reward + self.gamma * nst_action_predict_target[
                    np.argmax(nst_action_predict_model)]  # Using Q to get T is Double DQN
            target_f = st_predict[index]
            target_f[action] = target
            y.append(target_f)
            index += 1
        # Reshape for Keras Fit
        x_reshape = np.array(x).reshape(batch_size, self.nS)
        y_reshape = np.array(y)
        epoch_count = 1
        hist = self.model.fit(x_reshape, y_reshape, epochs=epoch_count, verbose=0)
        # Graph Losses
        for i in range(epoch_count):
            self.loss.append(hist.history['loss'][i])
            self.episode_loss.append(hist.history['loss'][i])
        # Decay Epsilon
        if self.epsilon > self.epsilon_min:
            self.epsilon *= self.epsilon_decay
            print("<------> New Epsilon value: " + str(self.epsilon))

    def save_model(self, filename):
        self.model_target.save(filename)

    def load_model(self, filename):
        self.model_target = load_model(filename)